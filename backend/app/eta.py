import math


# Approximate city centers for default user addresses (matching dataset bounds)
CITY_CENTERS: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
    "Vijayawada": (16.5062, 80.6480),
}

AVERAGE_CITY_SPEED_KM_PER_MIN = 0.42  # ~25 km/h urban courier speed (~2.4 min/km)
BASE_DISPATCH_MINUTES = 3


def default_coords_for_city(city: str) -> tuple[float, float]:
    """Return representative coordinates for a city, falling back to Bengaluru center."""
    for name, coords in CITY_CENTERS.items():
        if name.lower() == (city or "").strip().lower():
            return coords
    return CITY_CENTERS["Bengaluru"]


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def calculate_travel_minutes(lat1: float, lng1: float, lat2: float, lng2: float) -> tuple[float, int]:
    """Return (distance_km rounded to 2dp, travel_minutes integer)."""
    dist_km = haversine_km(lat1, lng1, lat2, lng2)
    road_km = dist_km * 1.25  # realistic urban road factor
    travel_min = max(4, math.ceil(road_km / AVERAGE_CITY_SPEED_KM_PER_MIN) + BASE_DISPATCH_MINUTES)
    return round(dist_km, 2), travel_min


def calculate_eta(prep_minutes: int, r_lat: float, r_lng: float, u_lat: float, u_lng: float) -> dict:
    """Delivery ETA = preparation time + distance-based travel time."""
    distance_km, travel_minutes = calculate_travel_minutes(r_lat, r_lng, u_lat, u_lng)
    return {
        "prep_minutes": int(prep_minutes),
        "distance_km": distance_km,
        "travel_minutes": travel_minutes,
        "eta_minutes": int(prep_minutes) + travel_minutes,
    }


def calculate_delivery_fee(distance_km: float, subtotal: int) -> int:
    """Simple transparent delivery fee based on distance and subtotal."""
    if subtotal == 0:
        return 0
    if subtotal >= 599:
        return 19
    return max(25, min(69, 25 + int(round(distance_km * 4))))


def calculate_taxes(subtotal: int) -> int:
    """5% GST rounded to nearest rupee."""
    return int(round(subtotal * 0.05))

