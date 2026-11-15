# Turns a Trafiklab departures response into simple rows for the table.


# Returns a short status text for one departure.
def get_status(departure):
    delay = departure.get("delay") or 0  # delay in seconds (negative = early)
    if departure.get("canceled"):
        return "Inställd"
    if not departure.get("is_realtime"):
        return "Enligt tidtabell"  # no live position, only the timetable
    if delay >= 60:
        return str(delay // 60) + " min sen"
    if delay <= -60:
        return str(-delay // 60) + " min tidig"
    return "I tid"  # less than one minute late or early


# Picks out time, line, destination, transport type and status for
# every departure, and returns them sorted by departure time.
def parse_departures(data):
    departures = []
    for departure in data.get("departures", []):
        route = departure.get("route") or {}

        # Use the realtime departure time if there is one,
        # otherwise the time from the timetable.
        departure_time = departure.get("scheduled") or ""
        if departure.get("is_realtime") and not departure.get("canceled"):
            departure_time = departure.get("realtime") or departure_time

        departures.append({
            "time": departure_time[11:16],  # "2026-11-13T14:05:00" -> "14:05"
            "sort_key": departure_time,     # the full date and time, for sorting
            "line": route.get("designation") or "-",
            # We use "direction" on purpose: route["destination"]["name"] is often empty.
            "destination": route.get("direction") or "Okänd",
            "transport_mode": route.get("transport_mode") or "",
            "status": get_status(departure),
        })

    departures.sort(key=lambda departure: departure["sort_key"])
    return departures


# Keeps only departures of one transport type: "ALL", "BUS", "TRAIN" or "BOAT".
def filter_departures(departures, transport_mode):
    if transport_mode == "ALL":
        return departures
    return [d for d in departures if d["transport_mode"] == transport_mode]
