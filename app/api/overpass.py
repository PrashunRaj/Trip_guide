"""
Overpass API client — FREE, no API key needed.

Queries OpenStreetMap for real Points of Interest (hotels, restaurants,
attractions) near a given coordinate.

Docs: https://wiki.openstreetmap.org/wiki/Overpass_API
"""

import logging
import requests

from app.config.settings import (
    OVERPASS_API_URL,
    OVERPASS_SEARCH_RADIUS_METERS,
    OVERPASS_MAX_RESULTS_PER_CATEGORY,
)

logger = logging.getLogger("ai-trip-planner")

# OSM tag mappings for categories we care about
CATEGORY_QUERIES = {
    "hotels": '[tourism=hotel]',
    "restaurants": '[amenity=restaurant]',
    "attractions": '[tourism=attraction]',
    "cafes": '[amenity=cafe]',
    "nightlife": '[amenity~"bar|pub|nightclub"]',
}


def _build_query(lat: float, lon: float, tag_filter: str, radius: int, limit: int) -> str:
    """Build a clean Overpass QL query string."""
    return (
        f'[out:json][timeout:15];'
        f'('
        f'node{tag_filter}(around:{radius},{lat},{lon});'
        f'way{tag_filter}(around:{radius},{lat},{lon});'
        f');'
        f'out center {limit};'
    )


def search_places(
    lat: float,
    lon: float,
    categories: list[str] | None = None,
    radius: int = OVERPASS_SEARCH_RADIUS_METERS,
) -> dict[str, list[dict]]:
    """
    Search for real places near a location using Overpass.
    """
    if categories is None:
        categories = ["hotels", "restaurants", "attractions"]

    results = {}

    # MANDATORY headers to prevent 406 / 403 errors from OpenStreetMap
    headers = {
        "User-Agent": "AITripPlanner/1.0 (test@example.com)",
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9"
    }

    for category in categories:
        tag_filter = CATEGORY_QUERIES.get(category)
        if not tag_filter:
            continue

        query = _build_query(lat, lon, tag_filter, radius, OVERPASS_MAX_RESULTS_PER_CATEGORY)

        try:
            resp = requests.get(
                OVERPASS_API_URL,
                params={"data": query},
                headers=headers,  # <--- Added strict headers here
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()

            places = []
            seen_names = set() # Prevent duplicates
            
            for element in data.get("elements", []):
                name = element.get("tags", {}).get("name")
                if not name or name in seen_names:
                    continue
                    
                seen_names.add(name)
                places.append({
                    "name": name,
                    "lat": element.get("lat") or element.get("center", {}).get("lat", 0),
                    "lon": element.get("lon") or element.get("center", {}).get("lon", 0),
                    "category": category,
                })
                
                if len(places) >= OVERPASS_MAX_RESULTS_PER_CATEGORY:
                    break

            results[category] = places
            logger.info(f"Overpass: found {len(places)} {category} near ({lat:.2f}, {lon:.2f})")

        except Exception as e:
            logger.error(f"Overpass query failed for '{category}': {e}")
            results[category] = []

    return results