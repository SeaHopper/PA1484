# Talks to Trafiklab over the internet, and loads our list of stops.
import json

import requests  # built into the board's firmware
import secrets   # Wi-Fi and API keys, kept only on our own computers

# Departures come from Trafiklab Realtime APIs, journeys from ResRobot.
# The two services use different API keys.
DEPARTURES_URL = "https://realtime-api.trafiklab.se/v1/departures/"
JOURNEYS_URL = "https://api.resrobot.se/v2.1/trip?format=json&numF=5"  # numF=5: five journeys


# Loads the 27 stops in Karlskrona that we picked (name and Trafiklab ID).
def load_stops():
    with open("stops.json") as file:
        return json.load(file)


# Downloads a web address and returns the answer as Python data (dicts and lists).
def get_json(url):
    try:
        response = requests.get(url, timeout=10)  # give up after 10 seconds
    except Exception:
        # Do not show the original error: it can contain the URL with our API key.
        raise RuntimeError("could not reach Trafiklab")
    status = response.status_code
    data = response.json() if status == 200 else None
    response.close()  # free the connection, the board only has a few
    if status != 200:
        raise RuntimeError("Trafiklab error " + str(status))  # 401 means wrong API key
    return data


# Gets the next departures from one stop.
def fetch_departures(stop_id):
    return get_json(DEPARTURES_URL + stop_id + "?key=" + secrets.TRAFIKLAB_API_KEY)


# Gets the next five journeys from one stop to another.
def fetch_journeys(from_id, to_id):
    key = getattr(secrets, "RESROBOT_API_KEY", "")  # "" if the key is missing
    if not key:
        raise RuntimeError("add RESROBOT_API_KEY to secrets.py")
    return get_json(JOURNEYS_URL + "&originId=" + from_id + "&destId=" + to_id + "&accessId=" + key)
