"""
Nominatim geocoding client — FREE, no API key needed.

Uses OpenStreetMap's Nominatim service to convert city names to coordinates.
Docs: https://nominatim.org/release-docs/latest/api/Search/

NOTE: Nominatim has a usage policy of max 1 request/second.
      We use it only for the initial geocode, so this is fine.
"""

import logging
import requests

from app.config.settings import NOMINATIM_SEARCH_URL

logger = logging.getLogger("ai-trip-planner")


def geocode(city_name: str) -> dict | None:
    """
    Geocode a city name to coordinates using Nominatim.

    Returns:
        {"name": str, "lat": float, "lon": float, "display_name": str}
        or None on failure.
    """
    try:
        resp = requests.get(
            NOMINATIM_SEARCH_URL,
            params={
                "q": city_name,
                "format": "json",
                "limit": 1,
                "addressdetails": 1,
            },
            headers={"User-Agent": "AI-Travel-Planner/1.0"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json()

        if not results:
            logger.warning(f"Nominatim returned no results for '{city_name}'")
            return None

        r = results[0]
        return {
            "name": r.get("name", city_name),
            "lat": float(r["lat"]),
            "lon": float(r["lon"]),
            "display_name": r.get("display_name", ""),
        }

    except Exception as e:
        logger.error(f"Nominatim geocoding failed for '{city_name}': {e}")
        return None
