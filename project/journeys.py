# Turns a ResRobot journey response into simple rows for the table:
# departure time, where to change (and when), and arrival time.


# Removes the municipality from a stop name, to save space on screen.
# "Karlskrona Centralstation (Karlskrona kn)" -> "Karlskrona Centralstation"
def short_name(name):
    return name.split(" (")[0]


# Processes up to five journeys returned by ResRobot.
# Each journey consists of one or more legs.
def parse_journeys(data):
    journeys = []
    for trip in data.get("Trip", [])[:5]:
        legs = trip["LegList"]["Leg"]
        if isinstance(legs, dict):  # a journey with a single leg is not in a list
            legs = [legs]

        # Keep only public transport rides, excluding walks and transfers.
        rides = []
        for leg in legs:
            if leg.get("type") == "JNY":
                rides.append(leg)

        if not rides:
            continue

        # Every ride after the first one starts at a stop where you change.
        # Show the departure time and stop name for each transfer.
        changes = []

        for leg in rides[1:]:
            departure_time = leg["Origin"]["time"][:5]
            stop_name = short_name(leg["Origin"]["name"])
            changes.append(departure_time + " " + stop_name)

        journeys.append({
            "depart": rides[0]["Origin"]["time"][:5],      # "14:05:00" -> "14:05"
            "changes": "\n".join(changes) or "Direct, no change",
            "arrive": rides[-1]["Destination"]["time"][:5],
        })
    return journeys
