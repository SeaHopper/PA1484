# Use realtime departure time when available and not canceled.
# Otherwise, use the scheduled departure time.
import json
import requests  # built into the board's firmware
import secrets   # Wi-Fi credentials and API keys.

# Departures come from Trafiklab Realtime APIs, journeys from ResRobot.
# The two services use different API keys.
DEPARTURES_URL = "https://realtime-api.trafiklab.se/v1/departures/"
JOURNEYS_URL = "https://api.resrobot.se/v2.1/trip?format=json&numF=5"  # numF=5: five journeys


# Loads the 27 stops in Karlskrona that we picked (name and Trafiklab ID).
def load_stops():
    with open("stops.json") as file:
        return json.load(file)


# Sends an HTTP GET request and returns the parsed JSON response.
def get_json(url):
    try:
        response = requests.get(url, timeout=10)
    except Exception:
        # Do not show the original error because it may contain the API key.
        raise RuntimeError("could not reach Trafiklab")

    try:
        status = response.status_code

        if status != 200:
            raise RuntimeError("Trafiklab error " + str(status))

        return response.json()
    finally:
        response.close()


# Fetches upcoming departures for the selected stop.
def fetch_departures(stop_id):
    return get_json(DEPARTURES_URL + stop_id + "?key=" + secrets.TRAFIKLAB_API_KEY)


# Requests five journeys between two selected stops.
def fetch_journeys(from_id, to_id):
    return get_json(JOURNEYS_URL + "&originId=" + from_id + "&destId=" + to_id + "&accessId=" + secrets.RESROBOT_API_KEY)
