# Manual test checklist

We test the app by hand on the board. For each check, write down who tested,
the date, the result (pass/fail) and any problem found (as a GitHub issue).

| Req. | Check | Expected result | Result |
| --- | --- | --- | --- |
| FR1 | Start the board | Start screen shows name, version, group 22 and all six members; Departures opens after 3 s | |
| FR2 | Departures with Wi-Fi | "LIVE - <stop>" and real departures: time, line, destination, status | |
| FR2 | Status texts | `I tid`, `N min sen`, `Inställd`, `Enligt tidtabell` appear when they should | |
| FR3 | Swipe | Swiping left/right reaches all three screens, also when swiping over the table | |
| FR4 | Settings screen | Stop, transport type, save, reset, theme, Wi-Fi and data status are shown | |
| FR5 | Stop dropdown | Choosing another of the 27 stops shows that stop's departures | |
| FR6 | Transport dropdown | All / Bus / Train / Ferry show only that type; "No departures of this type" if empty | |
| FR7 | Save defaults | Save, then press RESET on the board: stop, type and theme are the same | |
| FR8 | Reset to saved | Change settings, press Reset to saved: the saved values come back | |
| US4.1 | Auto refresh | The "updated" time in Settings changes about every 60 s | |
| US4.2 | Refresh button | Pressing Refresh updates the departures right away | |
| US4.3 | Status in Settings | Wi-Fi connected/not connected and live data OK/error are shown | |
| US5.1 | Journey screen | Swipe from Departures to reach the Journey screen | |
| US5.2 | Choose stops | From and To dropdowns list the 27 stops | |
| US5.3 | Search | Up to 5 journeys with departure time, change stops with times, arrival time | |
| — | No Wi-Fi | Turn off the hotspot: DEMO departures, clearly marked as not real | |
| — | Wi-Fi comes back | Turn the hotspot on again: switches back to LIVE by itself | |
| NFR3 | Attribution | "Data from Trafiklab.se - CC BY 4.0" visible on Departures and Settings | |
| NFR4 | Skeleton files | Nothing outside `project/` was changed | |

Note: uploading the app replaces the saved settings, so test saving with the
RESET button or by unplugging, not by uploading again.
