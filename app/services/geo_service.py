"""Service for geocoding postcodes via the Zippopotam.us public API."""

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

ZIPPOPOTAM_BASE = "https://api.zippopotam.us/us"

# New York reference coordinates (will be fetched lazily and cached)
_ny_coords: tuple[float, float] | None = None


async def fetch_coordinates(postcode: str) -> tuple[float, float]:
    """Return (latitude, longitude) for the given US postcode."""
    url = f"{ZIPPOPOTAM_BASE}/{postcode}"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url)
        resp.raise_for_status()
    data = resp.json()
    place = data["places"][0]
    return float(place["latitude"]), float(place["longitude"])


async def get_ny_coordinates() -> tuple[float, float]:
    """Fetch (and cache) the coordinates for New York's reference postcode."""
    global _ny_coords
    if _ny_coords is None:
        _ny_coords = await fetch_coordinates(settings.NY_POSTCODE)
        logger.info("Cached NY coordinates: %s", _ny_coords)
    return _ny_coords


VALID_DIRECTIONS = {"NE", "NW", "SE", "SW"}


def calculate_direction(lat: float, lng: float, ny_lat: float, ny_lng: float) -> str:
    """Return one of 'NE', 'NW', 'SE', 'SW' relative to New York."""
    ns = "N" if lat >= ny_lat else "S"
    ew = "E" if lng >= ny_lng else "W"
    direction = ns + ew
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"Unexpected direction '{direction}', must be one of {VALID_DIRECTIONS}")
    return direction
