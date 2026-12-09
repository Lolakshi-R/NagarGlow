import math
from typing import Optional, Tuple


EARTH_RADIUS_KM = 6371.0


def validate_coordinates(
    lat: Optional[float], lng: Optional[float]
) -> Tuple[bool, Optional[float], Optional[float]]:
    """Validate and coerce latitude/longitude values."""
    if lat is None or lng is None:
        return False, None, None
    try:
        lat_f = float(lat)
        lng_f = float(lng)
    except (TypeError, ValueError):
        return False, None, None

    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lng_f <= 180.0):
        return False, None, None
    return True, round(lat_f, 6), round(lng_f, 6)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(EARTH_RADIUS_KM * c, 2)


def format_coordinates(lat: Optional[float], lng: Optional[float]) -> str:
    """Return human-readable coordinate string."""
    valid, lat_f, lng_f = validate_coordinates(lat, lng)
    if not valid:
        return "Location not pinned"
    return f"{lat_f:.5f}, {lng_f:.5f}"
