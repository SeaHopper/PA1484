# Public Transport Information and Interaction on ESP32
PA1484, Group 22 

## Introduction
We developed a public transport app for Karlskrona that lets users check departures and plan journeys directly on a touchscreen. The app runs on a LilyGO ESP32-T4-S3 using MicroPython and LVGL. We use PlatformIO for development, Trafiklab Realtime APIs for departures and ResRobot v2.1 for journey search.

Users can search among 27 selected stops in Karlskrona, filter departures by transport type and save their preferred settings.


## Getting started
1. Install Visual Studio Code and the PlatformIO IDE extension.
2. Clone the repository and open it in Visual Studio Code.
3. Create an API key for Trafiklab Realtime APIs and ResRobot v2.1.
4. Copy `project/secrets_example.py` to `project/secrets.py`.
5. Enter your Wi-Fi credentials and both API keys in `secrets.py`.

The ESP32 requires a 2.4 GHz Wi-Fi network.


## Building and running
Connect the board via USB and open **PlatformIO > Project Tasks > t4s3-micropython > Custom**.

- Deploy complete project: installs the firmware and application on a new board.
- Flash Python application: uploads changes to the application without replacing the firmware.

If prompted, hold BOOT, press RESET and release BOOT. 

The app opens the Start screen and automatically moves to Departures after three seconds if the user stays there. Swipe left or right to move between the four screens:

- Start: Project information and team members.
- Departures: Live departures, updated every 60 seconds or by pressing Refresh.
- Journey: Search for and select two stops, then press Search to view up to five journeys with transfer and arrival times.
- Settings: Search for a stop, select a transport type, change the theme, save or restore settings, refresh departures and check connection status.

Without Wi-Fi, the departure screen shows clearly marked demo data. Journey search requires an internet connection.


## Features
Checked items are implemented, but not necessarily fully tested.

- [x] US1.1: Start screen with project name, version, group number and members.
- [x] US1.2B: Live departure time, line, destination and status.
- [x] US2.1: Swipe navigation between screens.
- [x] US3.1: Access to the settings screen.
- [x] US3.2C: Search for and select stops.
- [x] US3.3: Select bus, train, ferry or all using a dropdown.
- [x] US3.4: Save default settings and restore them after restarting.
- [x] US3.5: Reset current settings to the saved defaults.
- [x] US4.1: Automatically update departures every 60 seconds.
- [x] US4.2B: Manually refresh departures from Settings.
- [x] US4.3: Show Wi-Fi and live data status in Settings.
- [x] US5.1: Access to the journey screen.
- [x] US5.2B: Search for and select the starting and destination stops.
- [x] US5.3B: Show the top matching journey based on arrival time, including departure times at transfer stops.



## Quality assurance
We followed the testing strategy defined in our project plan.

- Functional testing: Individual functions were tested before integration.
- Integration testing: We checked that the backend, user interface, settings and APIs worked together.
- System testing: The complete application was tested on the ESP32 against the project requirements.
- Regression testing: Existing functionality was tested again after changes.
- Code review: We reviewed the source code to improve readability, consistency and documentation.

Most testing was done manually throughout development.
Issues were handled directly during development before the code was integrated, so no formal bug reports were created in GitHub.

The final version was tested successfully on the ESP32.

## Credits
Data from [Trafiklab.se](https://www.trafiklab.se/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filter and format the data for display.

The BTH/LILYGO skeleton and firmware retain their original licenses.
