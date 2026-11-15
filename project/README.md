# Public Transport Information and Interaction on ESP32

PA1484, Group 22. Version 1.0, November 2026.

A departure board for the LilyGO ESP32-T4-S3, written in MicroPython with LVGL.
It shows live departures from Trafiklab for 27 stops in Karlskrona that we
selected ourselves.

## Screens

Swipe left/right between the four screens.

- **Start** – project name, version, group number and members. Goes to
  Departures after 3 seconds.
- **Departures** – time, line, destination and status for the selected stop.
  Updates automatically every 60 seconds; **Refresh** updates right away.
  The heading row stays in place while the rows scroll.
- **Journey** – pick a start stop and a destination stop, press **Search**,
  and see the top 5 journeys: departure time, each stop where you change
  (with the time the next bus/train leaves) and arrival time. Uses ResRobot.
- **Settings** – choose the stop and the transport type (All, Bus, Train,
  Ferry) from dropdowns, save them as defaults, reset to the saved defaults,
  switch light/dark theme. Also shows the Wi-Fi status and the live data status.

Status texts: `I tid`, `3 min sen` (how late), `2 min tidig`, `Inställd`,
or `Enligt tidtabell` when Trafiklab has no realtime data for the trip.

Without Wi-Fi the app shows **demo** departures, clearly marked as not real.
As soon as Wi-Fi connects it switches to live data.

## Files

| File | What it does |
| --- | --- |
| `main.py` | The app: the four screens, the buttons and dropdowns, the 60-second timer. |
| `trafiklab_api.py` | Loads our stop list, fetches departures (Realtime API) and journeys (ResRobot). |
| `departures.py` | Picks out time, line, destination, type and status, sorts by time, filters by type. |
| `journeys.py` | Picks out departure time, change stops and arrival time for the top 5 journeys. |
| `settings.py` | Saves and loads the default settings in `settings.json` on the board. |
| `demo_departures.py` | Made-up departures shown when there is no Wi-Fi. |
| `stops.json` | Our 27 selected Karlskrona stops (name and Trafiklab ID). |
| `ui_fonts.py`, `fonts/` | Font with Swedish letters (å, ä, ö). |
| `upload_project.py` | Builds and uploads the app from a terminal. |
| `secrets.py` | Your Wi-Fi name, password and Trafiklab API key. Local only, never committed. |

Fetching departures happens directly in the timer, so the screen pauses for
a moment while Trafiklab answers. We chose this because it keeps the code simple.

## Setup

Copy `secrets_example.py` to `secrets.py` and fill in:

```python
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
TRAFIKLAB_API_KEY = "YOUR_API_KEY"         # Trafiklab Realtime APIs (departures)
RESROBOT_API_KEY = "YOUR_RESROBOT_API_KEY"  # ResRobot v2.1 (journey search)
```

The two keys are different. On trafiklab.se, add both "Trafiklab Realtime
APIs" and "ResRobot v2.1" to your project to get them.

The board only supports 2.4 GHz Wi-Fi, and not eduroam.

Upload from the `Finished Project` folder (the board's port is found automatically):

    py -3 project/upload_project.py

If asked, hold **BOOT**, tap **RESET**, release **BOOT**. Uploading replaces
the saved settings on the board, so save defaults again afterwards.

## Credits

Data from Trafiklab.se, CC BY 4.0. We filter and format the departure data.
https://creativecommons.org/licenses/by/4.0/

The firmware and skeleton files keep their original license. HTTP requests
use the `requests` module that is built into the board's firmware.
