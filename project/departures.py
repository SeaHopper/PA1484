# Turns a Trafiklab departures response into simple rows for the table.

# Determines the status of a departure based on realtime data.
def get_status(departure):
    delay = departure.get("delay") or 0  # delay in seconds 

    if departure.get("canceled"):
        return "Inställd"
    if not departure.get("is_realtime"):
        return "Enligt tidtabell"  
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

        # Use realtime departure time when available and not canceled.
        # Otherwise, use the scheduled departure time.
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


# Filters departures by transport type. "ALL" disables filtering.
def filter_departures(departures, transport_mode):
    if transport_mode == "ALL":
        return departures
    
    filtered_departures = []

    for departure in departures:
        if departure["transport_mode"] == transport_mode:
            filtered_departures.append(departure)

    return filtered_departures
