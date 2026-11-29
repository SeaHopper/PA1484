# Saves and loads the user's default settings in a file on the board.
import json

SETTINGS_FILE = "settings.json"

# Default settings used when saved values are unavailable.
FACTORY_DEFAULTS = {
    "stop_id": "740000230",
    "stop_name": "Karlskrona Centralstation",
    "transport_type": "All",
    "dark_mode": True,
}


# Returns the saved settings. If the file is missing or broken,
# the factory defaults are used instead.
def load_settings():
    settings = dict(FACTORY_DEFAULTS)  # a copy, so the defaults never change
    try:
        with open(SETTINGS_FILE) as file:
            saved = json.load(file)
        for key in FACTORY_DEFAULTS:
            if key in saved:
                settings[key] = saved[key]
    except (OSError, ValueError):  # Missing, unreadable or invalid JSON file.
        pass
    return settings


# Writes the settings to the file, so they are still there after a restart.
def save_settings(settings):
    with open(SETTINGS_FILE, "w") as file:
        json.dump(settings, file)
