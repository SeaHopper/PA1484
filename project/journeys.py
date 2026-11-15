# Turns a ResRobot journey response into simple rows for the table:
# departure time, where to change (and when), and arrival time.


# Removes the municipality from a stop name, to save space on screen.
# "Karlskrona Centralstation (Karlskrona kn)" -> "Karlskrona Centralstation"
def short_name(name):
    return name.split(" (")[0]


# Returns at most 5 journeys. A journey is made of "legs": one leg per
# bus/train/boat ride, plus walks between them.
def parse_journeys(data):
    journeys = []
    for trip in data.get("Trip", [])[:5]:
        legs = trip["LegList"]["Leg"]
        if isinstance(legs, dict):  # a journey with a single leg is not in a list
            legs = [legs]
        # Keep only the rides ("JNY"), not walks ("WALK") or transfers ("TRSF").
        rides = [leg for leg in legs if leg.get("type") == "JNY"]
        if not rides:
            continue

        # Every ride after the first one starts at a stop where you change.
        # Show the time the next ride leaves and the name of that stop.
        changes = []
        for leg in rides[1:]:
            changes.append(leg["Origin"]["time"][:5] + " " + short_name(leg["Origin"]["name"]))

        journeys.append({
            "depart": rides[0]["Origin"]["time"][:5],      # "14:05:00" -> "14:05"
            "changes": "\n".join(changes) or "Direct, no change",
            "arrive": rides[-1]["Destination"]["time"][:5],
        })
    return journeys
