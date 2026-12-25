"""Geolocation distance and delivery ETA estimation."""

from __future__ import annotations

import math

from app.core.config import get_settings

CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return earth_radius_km * c


def resolve_user_coordinates(
    user_lat: float | None,
    user_lng: float | None,
    user_city: str | None,
) -> tuple[float, float] | None:
    """Return explicit user coordinates or fall back to their city's centroid."""
    if user_lat is not None and user_lng is not None:
        return (user_lat, user_lng)
    if user_city:
        return CITY_CENTROIDS.get(user_city.strip().lower())
    return None


def estimate_travel_minutes(
    *,
    restaurant_lat: float | None,
    restaurant_lng: float | None,
    restaurant_city: str,
    user_lat: float | None = None,
    user_lng: float | None = None,
    user_city: str | None = None,
) -> int:
    """Estimate courier travel minutes from restaurant coordinates to user location."""
    settings = get_settings()
    if restaurant_lat is None or restaurant_lng is None:
        return settings.default_travel_minutes

    coords = resolve_user_coordinates(user_lat, user_lng, user_city or restaurant_city)
    if coords is None:
        return settings.default_travel_minutes

    dist_km = haversine_km(restaurant_lat, restaurant_lng, coords[0], coords[1])
    speed = max(5.0, settings.delivery_speed_kmph)
    buffer_mins = max(0, settings.delivery_buffer_minutes)
    travel = round((dist_km / speed) * 60.0 + buffer_mins)
    return max(4, min(60, travel))
