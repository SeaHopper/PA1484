# PA1484 Group 22 - Public Transport Information on LilyGO T4-S3.
#
# Main application module responsible for the user interface,
# application state, navigation and coordination of traffic data.
#
# The application consists of four screens:
#   1. Start       - Project information
#   2. Departures  - Live departure information
#   3. Journey     - Journey planning and transfer information
#   4. Settings    - User preferences and connection status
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
from stop_search import create_keyboard, search_stops

VERSION = "Version 1.0"
REFRESH_MS = 60_000  

# The names shown in the dropdown, and the names Trafiklab uses for them.
TRANSPORT_TYPES = ["All", "Bus", "Train", "Ferry"]
API_MODES = {"All": "ALL", "Bus": "BUS", "Train": "TRAIN", "Ferry": "BOAT"}

TEAL = lv.color_hex(0x166B70)  # main colour for buttons and highlights

# Manages the application lifecycle, UI components and user interactions.
class App:
    def __init__(self):
        # Start the screen and touch panel (ready-made code from the course).
        self.board = start_board()
        # Load our fonts, which include the Swedish letters å, ä and ö.
        self.fonts = load_fonts()
        self.font20 = self.fonts[1]
        self.font28 = self.fonts[2]

        self.stops = load_stops()          
        self.settings = load_settings()    # saved defaults, or factory defaults
        self.departures = []               
        self.live = False                  # True = showing live data, False = demo
        self.was_connected = False         # Wi-Fi state at the last check
        self.last_update = time.ticks_ms() # last departure update attempt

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

        # Disable the built-in scrolling because it is slow on the ESP32.
        # Instead, handle swipe gestures manually to switch screens without animation.
        self.tiles.remove_flag(lv.obj.FLAG.SCROLLABLE)
        lv.screen_active().add_event_cb(self.on_swipe, lv.EVENT.GESTURE, None)

        # Initialize the interface using the current application settings.
        self.apply_theme()
        self.show_settings()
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

    # Creates a dropdown list with an optional callback for selection changes.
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

    # Fills a table with rows of data.
    def fill_table(self, table, rows, column_count):
        table.set_row_count(len(rows) or 1)  # Keep at least one row when there are no results.
        for column in range(column_count):
            table.set_cell_value(0, column, "")  # clear old data from the first row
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
        self.label(tile, "Line", 124, 100)
        self.label(tile, "Destination", 194, 100)
        self.label(tile, "Status", 494, 100)
        self.departure_table = self.table(tile, 128, 250, [100, 70, 270, 130])

        self.note_label = self.label(tile, "", 16, 388)
        self.label(tile, "Data: Trafiklab.se, CC BY 4.0", 16, 416)  # required attribution

    # Fetches and processes live departures for the selected stop.
    # Uses demo data when Wi-Fi is unavailable.
    # The interface pauses while waiting for the API response.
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
                self.data_label.set_text("Live data: failed to update")
            self.live = True
        else:
            self.wifi_label.set_text("Wi-Fi: not connected")
            self.data_label.set_text("Live data: off, showing demo")
            self.live = False
            self.connect_wifi()  # try again, it may work next time
        self.show_departures()

    # Displays live or demo departures filtered by the selected transport type.
    # Limits live departures to 20 entries.
    def show_departures(self):
        mode = API_MODES[self.settings["transport_type"]]
        if self.live:
            self.source_label.set_text("LIVE - " + self.settings["stop_name"])
            departures = filter_departures(self.departures, mode)[:20]
            if departures:
                self.note_label.set_text("Updates every 60 seconds")
            else:
                self.note_label.set_text("No departures")
        else:
            self.source_label.set_text("DEMO - no Wi-Fi, not real departures")
            departures = filter_departures(DEMO_DEPARTURES, mode)
            self.note_label.set_text("Waiting for Wi-Fi...")
        
        # Convert each departure into a table row.
        rows = []
        for departure in departures:
            row = [departure["time"], departure["line"], departure["destination"], departure["status"]]
            rows.append(row)
        self.fill_table(self.departure_table, rows, 4)

    # Called when the Refresh button is tapped.
    def on_refresh(self, event):
        self.update_departures()

    # ---------- Screen 3: Journey ----------

    def journey_screen(self, tile):
        self.label(tile, "Journey", 16, 12, big=True)
        self.button(tile, "Search", 440, 8, 140, self.on_journey_search)

        # Set the initial departure and destination stops.
        self.from_stop = self.stops[8] 
        self.to_stop=self.stops[7]

        # Create the departure stop input field.
        self.label(tile, "From", 16, 54)
        self.from_input = lv.textarea(tile)
        self.from_input.set_one_line(True)
        self.from_input.set_size(278,44)
        self.from_input.set_pos(16,82)
        self.from_input.set_text(self.from_stop["name"])

        # Create the destination stop input field.
        self.label(tile, "To", 306, 54)
        self.to_input = lv.textarea(tile)
        self.to_input.set_one_line(True)
        self.to_input.set_size(278, 44)
        self.to_input.set_pos(306, 82)
        self.to_input.set_text(self.to_stop["name"])

        # Create the journey table and its column headings.
        self.label(tile, "Depart", 24, 144)
        self.label(tile, "Change at (departs)", 124, 144)
        self.label(tile, "Arrive", 484, 144)
        self.journey_table = self.table(tile, 172, 206, [100, 360, 100])

        self.journey_note = self.label(tile, "Choose two stops and press Search", 16, 388)
        self.label(tile, "Data: Trafiklab.se (ResRobot), CC BY 4.0", 16, 416)

        # Create the list of matching stops.
        self.search_results = lv.list(tile)
        self.search_results.set_size(568, 110)
        self.search_results.set_pos(16, 130)

        # Create a shared keyboard for both input fields.
        self.journey_keyboard = create_keyboard(tile, self.from_input)
        self.journey_keyboard.set_size(600, 200)
        self.journey_keyboard.align(lv.ALIGN.BOTTOM_MID, 0, 0)

        # Hide the search widgets until an input field is tapped.
        self.search_results.add_flag(lv.obj.FLAG.HIDDEN)
        self.journey_keyboard.add_flag(lv.obj.FLAG.HIDDEN)

        # Open stop search on tap and update results when the text changes.
        self.from_input.add_event_cb(self.open_from_search, lv.EVENT.CLICKED, None)
        self.to_input.add_event_cb(self.open_to_search, lv.EVENT.CLICKED, None)
        self.from_input.add_event_cb(self.on_journey_stop_search, lv.EVENT.VALUE_CHANGED, None)
        self.to_input.add_event_cb(self.on_journey_stop_search, lv.EVENT.VALUE_CHANGED, None)

    # Open the stop search for the selected input field.
    def open_from_search(self, event):
        self.open_journey_stop_search(self.from_input)

    def open_to_search(self, event):
        self.open_journey_stop_search(self.to_input)

    # Opens the stop search and connects the keyboard to the selected input field.
    def open_journey_stop_search(self, text_box):
        self.journey_input = text_box
        self.journey_keyboard.set_textarea(text_box)

        self.search_results.remove_flag(lv.obj.FLAG.HIDDEN)
        self.journey_keyboard.remove_flag(lv.obj.FLAG.HIDDEN)

        text_box.set_text("")

    # Updates the list of matching stops when the search text changes.
    def on_journey_stop_search(self, event):
        if self.journey_keyboard.has_flag(lv.obj.FLAG.HIDDEN):  # Only search while the keyboard is visible.
            return

        text = self.journey_input.get_text()
        matches = search_stops(self.stops, text)

        self.search_results.clean()

        for stop in matches:
            button = self.search_results.add_button(None, stop["name"])

            # Register a callback to handle the selected stop.
            button.add_event_cb(
                lambda event, selected=stop: self.on_journey_stop(selected),
                lv.EVENT.CLICKED,
                None
            )

    # Saves the selected stop and closes the stop search.
    def on_journey_stop(self, stop):
        if self.journey_input is self.from_input:
            self.from_stop = stop
        else:
            self.to_stop = stop

        self.search_results.add_flag(lv.obj.FLAG.HIDDEN)
        self.journey_keyboard.add_flag(lv.obj.FLAG.HIDDEN)

        self.journey_input.set_text(stop["name"])

    # Validates the selected stops and fetches journeys from ResRobot.
    # Displays the search results or an error message.
    def on_journey_search(self, event):
        from_stop = self.from_stop
        to_stop = self.to_stop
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

        # Convert each journey into a table row.
        rows = []

        for journey in journeys:
            row = [journey["depart"], journey["changes"], journey["arrive"]]
            rows.append(row)

        self.fill_table(self.journey_table, rows, 3)

    # ---------- Screen 4: Settings ----------
    def settings_screen(self, tile):
        self.label(tile, "Settings", 16, 12, big=True)
        self.label(tile, "Stop", 16, 60)

        self.stop_input =lv.textarea(tile)
        self.stop_input.set_size(340,44)
        self.stop_input.set_pos(16,88)
        self.stop_input.set_text(self.settings["stop_name"])

        # Open stop search on tap and update results when the text changes.
        self.stop_input.add_event_cb(self.open_stop_search, lv.EVENT.CLICKED, None)
        self.stop_input.add_event_cb(self.on_stop_search, lv.EVENT.VALUE_CHANGED, None)

        # Create the transport type dropdown.
        self.label(tile, "Transport type", 372, 60)
        self.type_dropdown = self.dropdown(tile, TRANSPORT_TYPES, 372, 88, 210, self.on_type)

        # Create the settings action buttons.
        self.button(tile, "Save defaults", 16, 150, 180, self.on_save)
        self.button(tile, "Reset to saved", 208, 150, 180, self.on_reset)
        self.button(tile, "Light / dark", 400, 150, 182, self.on_theme)
        self.button(tile, "Refresh", 400, 250, 182, self.on_refresh)

        self.message_label = self.label(tile, "", 16, 214)   # feedback on settings changes
        self.wifi_label = self.label(tile, "", 16, 260)     # Wi-Fi connection status
        self.data_label = self.label(tile, "", 16, 290)     # live data update status
        self.label(tile, "Data from Trafiklab.se, CC BY 4.0\n"
                   "creativecommons.org/licenses/by/4.0/", 16, 360)

        # Create the list of matching stops.
        self.stop_results = lv.list(tile)
        self.stop_results.set_size(568,100)
        self.stop_results.set_pos(16, 132)

        # Create the keyboard for the stop input field.
        self.stop_keyboard = create_keyboard(tile, self.stop_input)
        self.stop_keyboard.set_size(600, 200)
        self.stop_keyboard.align(lv.ALIGN.BOTTOM_MID, 0,0)

        # Hide the search widgets until the input field is tapped.
        self.stop_results.add_flag(lv.obj.FLAG.HIDDEN)
        self.stop_keyboard.add_flag(lv.obj.FLAG.HIDDEN)

    # Updates the settings screen to reflect the current settings.
    def show_settings(self):
        self.stop_results.add_flag(lv.obj.FLAG.HIDDEN)
        self.stop_keyboard.add_flag(lv.obj.FLAG.HIDDEN)

        self.stop_input.set_text(self.settings["stop_name"])

        self.type_dropdown.set_selected(TRANSPORT_TYPES.index(self.settings["transport_type"]))

    # Shows the stop search list and keyboard when the input field is tapped.
    def open_stop_search(self, event):
        self.stop_results.remove_flag(lv.obj.FLAG.HIDDEN)
        self.stop_keyboard.remove_flag(lv.obj.FLAG.HIDDEN)

        self.stop_input.set_text("")

    # Updates the list of matching stops when the search text changes.
    def on_stop_search(self, event):
        if self.stop_keyboard.has_flag(lv.obj.FLAG.HIDDEN): # Only search while the keyboard is visible.
            return

        text = self.stop_input.get_text()
        matches = search_stops(self.stops, text)
        self.stop_results.clean()

        for stop in matches:
            button = self.stop_results.add_button(None, stop["name"])
            button.add_event_cb(
                lambda event, selected=stop: self.on_stop(selected),
                lv.EVENT.CLICKED,
                None
            )

    # Updates the selected departure stop and fetches its departures.
    def on_stop(self, stop):
        self.settings["stop_id"] = stop["id"]
        self.settings["stop_name"] = stop["name"]

        self.stop_results.add_flag(lv.obj.FLAG.HIDDEN)
        self.stop_keyboard.add_flag(lv.obj.FLAG.HIDDEN)

        self.stop_input.set_text(stop["name"])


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
        self.show_settings()
        self.apply_theme()
        self.message_label.set_text("Back to the saved settings.")
        self.update_departures()

    # Applies LVGL's default theme using the selected light or dark mode.
    def apply_theme(self):
        display = lv.display_get_default()
        theme = lv.theme_default_init(display, TEAL, TEAL, self.settings["dark_mode"], self.font20)
        display.set_theme(theme)

    # ---------- Wi-Fi ----------
    # Attempts to connect to the configured Wi-Fi network.
    def connect_wifi(self):
        try:
            self.wifi.connect(WIFI_SSID, WIFI_PASSWORD)
        except OSError:
            pass  # Ignore connection errors to keep the app running.

    # Runs every second. Fetches new departures when Wi-Fi has just
    # connected or disconnected, or when 60 seconds have passed.
    def on_timer(self, timer):
        connected = self.wifi.isconnected()
        wifi_changed = connected != self.was_connected
        time_is_up = time.ticks_diff(time.ticks_ms(), self.last_update) >= REFRESH_MS
        if wifi_changed or time_is_up:
            self.was_connected = connected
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
