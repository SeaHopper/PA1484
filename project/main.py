# PA1484 Group 22 - public transport departure board for the LilyGO T4-S3.
#
# The app has four screens placed side by side. The user swipes between them:
#   1. Start       - project name, version, group number and team members
#   2. Departures  - live departures for the chosen stop (updates every 60 s)
#   3. Journey     - top 5 journeys between two stops, with change points
#   4. Settings    - stop, transport type, theme, save/reset, Wi-Fi status
import time

import lvgl as lv
import network

from board_lvgl import start_board
from demo_departures import DEMO_DEPARTURES
from departures import filter_departures, parse_departures
from journeys import parse_journeys
from secrets import WIFI_PASSWORD, WIFI_SSID
from settings import load_settings, save_settings
from trafiklab_api import fetch_departures, fetch_journeys, load_stops
from ui_fonts import load_fonts

VERSION = "Version 1.0"
REFRESH_MS = 60_000  # how often live departures are fetched (60 seconds)

# The names shown in the dropdown, and the names Trafiklab uses for them.
TRANSPORT_TYPES = ["All", "Bus", "Train", "Ferry"]
API_MODES = {"All": "ALL", "Bus": "BUS", "Train": "TRAIN", "Ferry": "BOAT"}

TEAL = lv.color_hex(0x166B70)  # main colour for buttons and highlights


class App:
    def __init__(self):
        # Start the screen and touch panel (ready-made code from the course).
        self.board = start_board()
        # Load our fonts, which include the Swedish letters å, ä and ö.
        self.fonts = load_fonts()
        self.font20 = self.fonts[1]
        self.font28 = self.fonts[2]

        self.stops = load_stops()          # our 27 Karlskrona stops
        self.settings = load_settings()    # saved defaults, or factory defaults
        self.departures = []               # the latest live departures
        self.live = False                  # True = showing live data, False = demo
        self.was_connected = False         # Wi-Fi state at the last check
        self.last_update = time.ticks_ms() # when departures were last fetched

        # Turn on Wi-Fi. It connects in the background while the app starts.
        self.wifi = network.WLAN(network.STA_IF)
        self.wifi.active(True)
        self.connect_wifi()

        # A tileview holds the four screens side by side.
        self.tiles = lv.tileview(lv.screen_active())
        self.start_screen(self.tiles.add_tile(0, 0, lv.DIR.NONE))
        self.departures_screen(self.tiles.add_tile(1, 0, lv.DIR.NONE))
        self.journey_screen(self.tiles.add_tile(2, 0, lv.DIR.NONE))
        self.settings_screen(self.tiles.add_tile(3, 0, lv.DIR.NONE))
        self.screen_number = 0  # which screen is showing (0 = start)

        # The screens do not slide with the finger: sliding redraws the whole
        # display many times and is slow on this board. Instead, a swipe
        # switches to the next screen at once (see on_swipe below).
        self.tiles.remove_flag(lv.obj.FLAG.SCROLLABLE)
        lv.screen_active().add_event_cb(self.on_swipe, lv.EVENT.GESTURE, None)

        self.apply_theme()
        self.show_settings_on_dropdowns()
        self.show_departures()

        # After 3 seconds, move from the start screen to the departures.
        timer = lv.timer_create(self.go_to_departures, 3000, None)
        timer.set_repeat_count(1)  # run only once
        # Every second, check Wi-Fi and whether it is time to update.
        lv.timer_create(self.on_timer, 1000, None)

    # ---------- Small helpers that create widgets ----------

    # Creates a text label at position (x, y). big=True uses the large font.
    def label(self, parent, text, x, y, big=False):
        label = lv.label(parent)
        label.set_text(text)
        label.set_pos(x, y)
        if big:
            label.set_style_text_font(self.font28, 0)
        return label

    # Creates a button that calls `callback` when it is tapped.
    def button(self, parent, text, x, y, width, callback):
        button = lv.button(parent)
        button.set_size(width, 44)
        button.set_pos(x, y)
        button.set_style_shadow_width(0, 0)  # shadows make the screen slower to draw
        lv.label(button).set_text(text)
        button.get_child(0).center()
        button.add_event_cb(callback, lv.EVENT.CLICKED, None)

    # Creates a dropdown list. If `callback` is given, it is called
    # whenever the user picks a new option.
    def dropdown(self, parent, options, x, y, width, callback):
        dropdown = lv.dropdown(parent)
        dropdown.set_options("\n".join(options))  # LVGL wants one option per line
        dropdown.set_size(width, 44)
        dropdown.set_pos(x, y)
        dropdown.get_list().set_style_text_font(self.font20, 0)  # å, ä, ö in the list
        if callback:
            dropdown.add_event_cb(callback, lv.EVENT.VALUE_CHANGED, None)
        return dropdown

    # Creates a table with the given column widths. Each row is one
    # departure or journey. The table scrolls up and down.
    def table(self, parent, y, height, column_widths):
        table = lv.table(parent)
        table.set_pos(8, y)
        table.set_size(584, height)
        for column in range(len(column_widths)):
            table.set_column_width(column, column_widths[column])
        return table

    # Puts rows of text into a table. `rows` is a list of lists of strings.
    def fill_table(self, table, rows, column_count):
        table.set_row_count(len(rows) or 1)  # a table must have at least one row
        for column in range(column_count):
            table.set_cell_value(0, column, "")  # clear the first row if empty
        for row in range(len(rows)):
            for column in range(column_count):
                table.set_cell_value(row, column, rows[row][column])

    # ---------- Screen 1: Start ----------

    def start_screen(self, tile):
        self.label(tile, "PA1484 / Group 22", 30, 20)
        self.label(tile, "Public Transport Information\nand Interaction on ESP32", 30, 70, big=True)
        self.label(tile, "Mio Kimondo Öberg\nMuhammad Ghali Alshallet\nDavid Åkesson", 30, 200)
        self.label(tile, "Lobke Scholten\nSidra Sharaf\nHadi Abd Alaal", 320, 200)
        self.label(tile, VERSION, 30, 380)
        self.label(tile, "Swipe left  >", 430, 380)

    # ---------- Screen 2: Departures ----------

    def departures_screen(self, tile):
        self.label(tile, "Departures", 16, 12, big=True)
        self.button(tile, "Refresh", 440, 8, 140, self.on_refresh)
        self.source_label = self.label(tile, "", 16, 62)  # "LIVE - stop" or "DEMO"

        # The column headings are labels, so they stay in place
        # while the table below them scrolls.
        self.label(tile, "Time", 24, 100)
        self.label(tile, "Line", 104, 100)
        self.label(tile, "Destination", 174, 100)
        self.label(tile, "Status", 404, 100)
        self.departure_table = self.table(tile, 128, 250, [80, 70, 230, 190])

        self.note_label = self.label(tile, "", 16, 388)
        self.label(tile, "Data: Trafiklab.se, CC BY 4.0", 16, 416)  # required attribution

    # ---------- Screen 3: Journey ----------

    def journey_screen(self, tile):
        self.label(tile, "Journey", 16, 12, big=True)
        self.button(tile, "Search", 440, 8, 140, self.on_journey_search)

        names = [stop["name"] for stop in self.stops]
        self.label(tile, "From", 16, 60)
        self.from_dropdown = self.dropdown(tile, names, 70, 54, 220, None)
        self.label(tile, "To", 306, 60)
        self.to_dropdown = self.dropdown(tile, names, 340, 54, 240, None)
        # Start with a common trip: Centralstation -> Campus Gräsvik
        # (positions 8 and 7 in stops.json).
        self.from_dropdown.set_selected(8)
        self.to_dropdown.set_selected(7)

        self.label(tile, "Depart", 24, 110)
        self.label(tile, "Change at (departs)", 124, 110)
        self.label(tile, "Arrive", 484, 110)
        self.journey_table = self.table(tile, 138, 240, [100, 360, 100])

        self.journey_note = self.label(tile, "Choose two stops and press Search", 16, 388)
        self.label(tile, "Data: Trafiklab.se (ResRobot), CC BY 4.0", 16, 416)

    # Called when the Search button is tapped: finds the top 5 journeys.
    def on_journey_search(self, event):
        from_stop = self.stops[self.from_dropdown.get_selected()]
        to_stop = self.stops[self.to_dropdown.get_selected()]
        if from_stop == to_stop:
            self.journey_note.set_text("Choose two different stops")
            return
        if not self.wifi.isconnected():
            self.journey_note.set_text("No Wi-Fi, cannot search")
            return

        self.journey_note.set_text("Searching...")
        lv.refr_now(None)  # draw the text now, before the screen pauses for the request
        try:
            journeys = parse_journeys(fetch_journeys(from_stop["id"], to_stop["id"]))
            self.journey_note.set_text(str(len(journeys)) + " journeys found")
        except Exception as error:
            journeys = []
            self.journey_note.set_text("Search failed: " + str(error))

        rows = [[j["depart"], j["changes"], j["arrive"]] for j in journeys]
        self.fill_table(self.journey_table, rows, 3)

    # ---------- Screen 4: Settings ----------

    def settings_screen(self, tile):
        self.label(tile, "Settings", 16, 12, big=True)

        self.label(tile, "Stop", 16, 60)
        names = [stop["name"] for stop in self.stops]
        self.stop_dropdown = self.dropdown(tile, names, 16, 88, 340, self.on_stop)

        self.label(tile, "Transport type", 372, 60)
        self.type_dropdown = self.dropdown(tile, TRANSPORT_TYPES, 372, 88, 210, self.on_type)

        self.button(tile, "Save defaults", 16, 150, 180, self.on_save)
        self.button(tile, "Reset to saved", 208, 150, 180, self.on_reset)
        self.button(tile, "Light / dark", 400, 150, 182, self.on_theme)

        self.message_label = self.label(tile, "", 16, 214)  # feedback after a tap
        self.wifi_label = self.label(tile, "", 16, 260)     # Wi-Fi status
        self.data_label = self.label(tile, "", 16, 290)     # live data status
        self.label(tile, "Data from Trafiklab.se, CC BY 4.0\n"
                   "creativecommons.org/licenses/by/4.0/", 16, 360)

    # Makes the dropdowns show the stop and transport type in self.settings.
    def show_settings_on_dropdowns(self):
        for index in range(len(self.stops)):
            if self.stops[index]["id"] == self.settings["stop_id"]:
                self.stop_dropdown.set_selected(index)
        self.type_dropdown.set_selected(TRANSPORT_TYPES.index(self.settings["transport_type"]))

    # A new stop was picked: remember it and fetch its departures.
    def on_stop(self, event):
        stop = self.stops[self.stop_dropdown.get_selected()]
        self.settings["stop_id"] = stop["id"]
        self.settings["stop_name"] = stop["name"]
        self.message_label.set_text("Stop changed (press Save to keep it)")
        self.update_departures()

    # A new transport type was picked. The filter runs on the departures
    # we already have, so nothing new needs to be fetched.
    def on_type(self, event):
        self.settings["transport_type"] = TRANSPORT_TYPES[self.type_dropdown.get_selected()]
        self.message_label.set_text("Filter changed (press Save to keep it)")
        self.show_departures()

    # Switches between dark and light theme.
    def on_theme(self, event):
        self.settings["dark_mode"] = not self.settings["dark_mode"]
        self.apply_theme()
        self.message_label.set_text("Theme changed (press Save to keep it)")

    # Saves the current settings so they are loaded after a restart.
    def on_save(self, event):
        save_settings(self.settings)
        self.message_label.set_text("Saved! These settings are used after restart.")

    # Throws away unsaved changes and goes back to the last saved settings.
    def on_reset(self, event):
        self.settings = load_settings()
        self.show_settings_on_dropdowns()
        self.apply_theme()
        self.message_label.set_text("Back to the saved settings.")
        self.update_departures()

    # Uses LVGL's built-in theme, which colours every button, list and
    # text for us, in either dark or light mode.
    def apply_theme(self):
        display = lv.display_get_default()
        theme = lv.theme_default_init(display, TEAL, TEAL, self.settings["dark_mode"], self.font20)
        display.set_theme(theme)

    # ---------- Wi-Fi and departures ----------

    # Asks the Wi-Fi chip to connect. It keeps trying in the background.
    def connect_wifi(self):
        try:
            self.wifi.connect(WIFI_SSID, WIFI_PASSWORD)
        except OSError:
            pass  # it is already busy connecting, which is fine

    # Runs every second. Fetches new departures when Wi-Fi has just
    # connected or disconnected, or when 60 seconds have passed.
    def on_timer(self, timer):
        connected = self.wifi.isconnected()
        wifi_changed = connected != self.was_connected
        time_is_up = time.ticks_diff(time.ticks_ms(), self.last_update) >= REFRESH_MS
        if wifi_changed or time_is_up:
            self.was_connected = connected
            self.update_departures()

    # Fetches new departures from Trafiklab. Without Wi-Fi we show demo
    # data instead. The screen pauses for about a second during the request.
    def update_departures(self):
        self.last_update = time.ticks_ms()
        if self.wifi.isconnected():
            self.wifi_label.set_text("Wi-Fi: connected")
            try:
                data = fetch_departures(self.settings["stop_id"])
                self.departures = parse_departures(data)
                updated = data.get("timestamp", "")[11:16]  # "2026-11-13T14:05:00" -> "14:05"
                self.data_label.set_text("Live data: OK, updated " + updated)
            except Exception:
                self.departures = []
                self.data_label.set_text("Live data: error, check the API key")
            self.live = True
        else:
            self.wifi_label.set_text("Wi-Fi: not connected")
            self.data_label.set_text("Live data: off, showing demo")
            self.live = False
            self.connect_wifi()  # try again, it may work next time
        self.show_departures()

    # Fills the departures table with up to 20 departures of the chosen type.
    def show_departures(self):
        mode = API_MODES[self.settings["transport_type"]]
        if self.live:
            self.source_label.set_text("LIVE - " + self.settings["stop_name"])
            departures = filter_departures(self.departures, mode)[:20]
            self.note_label.set_text("Updates every 60 seconds" if departures else "No departures")
        else:
            self.source_label.set_text("DEMO - no Wi-Fi, not real departures")
            departures = filter_departures(DEMO_DEPARTURES, mode)
            self.note_label.set_text("Waiting for Wi-Fi...")

        rows = [[d["time"], d["line"], d["destination"], d["status"]] for d in departures]
        self.fill_table(self.departure_table, rows, 4)

    # Called when the Refresh button is tapped.
    def on_refresh(self, event):
        self.update_departures()

    # ---------- Navigation ----------

    # Shows screen number 0-3 straight away, without a slide animation.
    def show_screen(self, number):
        self.screen_number = number
        self.tiles.set_tile_by_index(number, 0, 0)  # last 0 = no animation

    # Called when the user swipes. Swipe left = next screen,
    # swipe right = previous screen.
    def on_swipe(self, event):
        direction = lv.indev_active().get_gesture_dir()
        if direction == lv.DIR.LEFT and self.screen_number < 3:
            self.show_screen(self.screen_number + 1)
        elif direction == lv.DIR.RIGHT and self.screen_number > 0:
            self.show_screen(self.screen_number - 1)

    # Called by the 3-second start timer. Only moves to the departures
    # if the user is still on the start screen.
    def go_to_departures(self, timer):
        if self.screen_number == 0:
            self.show_screen(1)


app = App()
