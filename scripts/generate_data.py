import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from datetime import datetime, timedelta, timezone

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# The demo always happens at this moment, so results do not change from day to day.
AS_OF = "2027-01-15T08:00:00+03:00"
DEMO_DAY = "2027-01-15"
NEXT_DAY = "2027-01-16"
HUB = "KWI"  # every Dunes Air flight in the demo leaves from Kuwait

# code: (city, latitude, longitude, hours ahead of UTC in January)
AIRPORTS = {
    "KWI": ("Kuwait City", 29.2266, 47.9689, 3),
    "RUH": ("Riyadh", 24.9576, 46.6988, 3),
    "DOH": ("Doha", 25.2731, 51.6081, 3),
    "DXB": ("Dubai", 25.2528, 55.3644, 4),
    "JED": ("Jeddah", 21.6796, 39.1565, 3),
    "AMM": ("Amman", 31.7226, 35.9932, 3),
    "BEY": ("Beirut", 33.8209, 35.4884, 2),
    "CAI": ("Cairo", 30.1219, 31.4056, 2),
    "IST": ("Istanbul", 41.2753, 28.7519, 3),
    "BOM": ("Mumbai", 19.0887, 72.8679, 5.5),
    "DEL": ("Delhi", 28.5665, 77.1031, 5.5),
    "HYD": ("Hyderabad", 17.2403, 78.4294, 5.5),
    "CDG": ("Paris", 49.0097, 2.5479, 1),
    "LHR": ("London", 51.4706, -0.4619, 0),
}
def distance_km(origin, destination):
    """Great-circle distance between two airports (haversine formula)."""
    _, lat1, lon1, _ = AIRPORTS[origin]
    _, lat2, lon2, _ = AIRPORTS[destination]
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return round(2 * 6371 * asin(sqrt(a)))

def local_time(moment, airport):
    """Write a moment in the airport's own local time."""
    offset = timezone(timedelta(hours=AIRPORTS[airport][3]))
    return moment.astimezone(offset).isoformat()


def flight(number, destination, departs, day=DEMO_DAY, delay=0, arrival_delay=None,
           cause=None, cancelled_at=None, economy=20, business=4):
    """Build one flight. Delays are in minutes."""
    departure = datetime.fromisoformat(f"{day}T{departs}:00+03:00")  # Kuwait time
    km = distance_km(HUB, destination)
    minutes_in_air = round((km / 800 * 60 + 30) / 5) * 5  # 800 km/h + 30 min, to 5 min
    arrival = departure + timedelta(minutes=minutes_in_air)

    if cancelled_at:
        status, new_departure, new_arrival = "CANCELLED", None, None
    else:
        if arrival_delay is None:
            arrival_delay = delay  # the usual case: it lands as late as it left
        status = "DELAYED" if delay else "ON_TIME"
        new_departure = local_time(departure + timedelta(minutes=delay), HUB)
        new_arrival = local_time(arrival + timedelta(minutes=arrival_delay), destination)

    return {
        "flight_id": f"{number}-{day}",
        "flight_number": number,
        "origin": HUB,
        "destination": destination,
        "distance_km": km,
        "scheduled_departure": local_time(departure, HUB),
        "scheduled_arrival": local_time(arrival, destination),
        "estimated_departure": new_departure,
        "estimated_arrival": new_arrival,
        "status": status,
        "cause": cause,
        "cancellation_notified_at": cancelled_at,
        "seats_available": {"economy": economy, "business": business},
    }


def build_flights():
    this_morning = f"{DEMO_DAY}T06:30:00+03:00"
    return [
        # --- On time and delayed ---
        flight("DN201", "RUH", "13:00"),
        flight("DN203", "RUH", "16:00", delay=119, cause="CREW"),            # just under 2 h
        flight("DN221", "DOH", "12:00", delay=120, cause="OPERATIONAL"),     # exactly 2 h
        flight("DN412", "DXB", "14:30", delay=240, cause="TECHNICAL"),       # the main demo
        flight("DN414", "DXB", "18:00", delay=240, cause="WEATHER"),         # same delay, no cash
        flight("DN601", "AMM", "11:00", delay=210, cause="SECURITY"),
        # Leaves 3 h 10 late but lands only 2 h 50 late: cash looks at ARRIVAL.
        flight("DN701", "CAI", "10:30", delay=190, arrival_delay=170, cause="CREW"),
        flight("DN721", "IST", "09:30", delay=180, cause="OPERATIONAL"),     # exactly 3 h
        flight("DN831", "HYD", "15:00", delay=300, cause="TECHNICAL"),       # exactly 5 h
        flight("DN801", "BOM", "13:30", delay=480, cause="ATC"),             # exactly 8 h
        flight("DN901", "LHR", "09:00", delay=360, cause="CREW"),            # over 3,500 km

        # --- Cancelled, each followed by the flights a passenger could move to ---
        # Jeddah: DN512 lands within 2 h but has no business seats; DN514 is much later.
        flight("DN510", "JED", "10:00", cause="TECHNICAL", cancelled_at=this_morning),
        flight("DN512", "JED", "11:30", economy=9, business=0),
        flight("DN514", "JED", "20:00"),
        # Delhi: passengers were told 18 days before, so no cash.
        flight("DN811", "DEL", "14:00", cause="CREW", cancelled_at="2026-12-28T14:00:00+03:00"),
        flight("DN813", "DEL", "15:30"),
        # Beirut: tonight's flight is full, so the next one with seats is tomorrow.
        flight("DN611", "BEY", "12:00", cause="AIRPORT_CLOSURE", cancelled_at=this_morning),
        flight("DN613", "BEY", "21:00", economy=0, business=0),
        flight("DN611", "BEY", "12:00", day=NEXT_DAY),
        # Paris: full cash is over the agent's limit, half cash is under it.
        flight("DN921", "CDG", "10:00", cause="OPERATIONAL", cancelled_at=this_morning),
        flight("DN923", "CDG", "11:45"),
    ]

def booking(pnr, flight_number, names, fare, cabin="economy", language="en", service=None):
    """Build one booking. The first name in the list is the lead passenger."""
    passengers = []
    for name in names:
        first, last = name.split(" ", 1)
        passengers.append({"first_name": first, "last_name": last, "special_service": None})
    passengers[0]["special_service"] = service
    lead = passengers[0]
    return {
        "pnr": pnr,
        "last_name": lead["last_name"],
        "flight_id": f"{flight_number}-{DEMO_DAY}",
        "cabin": cabin,
        "fare_per_passenger_kwd": fare,
        "language": language,
        "contact": {
            # example.com and +965 0000 can never belong to a real person
            "email": f"{lead['first_name']}.{lead['last_name']}@example.com".lower(),
            "phone": "+965 0000 " + f"{sum(map(ord, pnr)) * 17 % 10000:04d}",
        },
        "passengers": passengers,
    }


def build_bookings():
    family_of_6 = ["Khalid Al-Mutairi", "Noura Al-Mutairi", "Saad Al-Mutairi",
                   "Dana Al-Mutairi", "Fahad Al-Mutairi", "Reem Al-Mutairi"]
    group_of_7 = ["George Thomas", "Anna Thomas", "Peter Thomas", "Maria Thomas",
                  "John Varghese", "Leena Varghese", "Rohan Varghese"]
    return [
        # --- Delays ---
        booking("DN7K2P", "DN412", ["Imran Rahman"], 48),
        booking("DN4M9T", "DN412", ["Sara Rahman"], 52),  # same last name, different booking
        booking("DN2W6H", "DN414", ["Layla Haddad", "Omar Haddad"], 45, language="ar"),
        booking("DN8C3J", "DN201", ["Yousef Al-Harbi"], 38, language="ar"),
        booking("DN5R7V", "DN203", ["Mona Saleh"], 38, language="ar"),
        booking("DN9B4X", "DN221", ["David Miller"], 35),
        booking("DN3G8L", "DN601", ["Rania Khoury"], 62, language="ar"),
        booking("DN6T2N", "DN701", ["Hassan Mostafa"], 70, language="ar"),
        booking("DN4H5Q", "DN721", ["Elif Kaya", "Murat Kaya"], 95),
        booking("DN8P3D", "DN831", ["Anil Menon"], 88),
        booking("DN2X9F", "DN801", ["Priya Shah"], 82),
        booking("DN7L4R", "DN901", ["Emma Clark"], 210),

        # --- Cancellations ---
        booking("DN5J6W", "DN510", ["Ahmed Nasser"], 55, language="ar"),
        booking("DN3V8K", "DN510", ["Huda Al-Otaibi"], 160, cabin="business", language="ar"),
        booking("DN9D2M", "DN811", ["Rahul Verma"], 90),
        booking("DN6F7B", "DN611", ["Nadine Aoun"], 75, language="ar"),
        booking("DN4Q3C", "DN921", ["Claire Dubois"], 195),

        # --- Bookings that must go to a human ---
        booking("DN8N5G", "DN412", ["Zaid Hamdan"], 48, language="ar", service="UMNR"),
        booking("DN2T7S", "DN221", ["Mary Joseph"], 35, service="MEDA"),
        booking("DN7W9P", "DN414", ["Ibrahim Qasem"], 45, language="ar", service="WCHR"),
        booking("DN5C4H", "DN831", group_of_7, 80),
        booking("DN3K6Y", "DN831", family_of_6, 80, language="ar"),  # 6 is still allowed
    ]




def save(filename, content):
    text = json.dumps(content, indent=2, ensure_ascii=False) + "\n"
    (DATA_DIR / filename).write_text(text, encoding="utf-8")


def main():
    airports = []
    for code, (city, lat, lon, offset) in AIRPORTS.items():
        airports.append({
            "code": code,
            "city": city,
            "latitude": lat,
            "longitude": lon,
            "utc_offset_hours": offset,
        })
    save("airports.json", airports)
    flights = build_flights()
    save("flights.json", {"as_of": AS_OF, "flights": flights})
    bookings = build_bookings()
    save("bookings.json", bookings)
    print(f"Wrote {len(airports)} airports, {len(flights)} flights, {len(bookings)} bookings")
    


if __name__ == "__main__":
    main()