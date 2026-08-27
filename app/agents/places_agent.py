# """
# Places Agent — Uses Nominatim + Overpass (FREE, no keys) to find real places.

# Flow:
#   1. Geocode destination via Nominatim → lat/lon
#   2. Query Overpass for real hotels, restaurants, attractions nearby
#   3. Return top 5 place names per category

# Why? LLMs hallucinate place names. Injecting real place names from
# OpenStreetMap into the prompt ensures the itinerary references actual
# businesses and landmarks.
# """

# import logging
# import time

# from app.api.nominatim import geocode
# from app.api.overpass import search_places
# from app.models.schemas import TravelPlanState

# logger = logging.getLogger("ai-trip-planner")

# MAX_RETRIES = 2

# # Map user interests to Overpass search categories
# INTEREST_TO_CATEGORIES = {
#     "food": ["restaurants", "cafes"],
#     "art": ["attractions"],
#     "history": ["attractions"],
#     "nature": ["attractions"],
#     "adventure": ["attractions"],
#     "shopping": [],            # Overpass doesn't have a great tag for this
#     "beach": ["attractions"],
#     "nightlife": ["nightlife"],
# }


# def _interests_to_categories(interests: list[str]) -> list[str]:
#     """Convert user interests to Overpass search categories."""
#     categories = {"hotels", "restaurants", "attractions"}  # Always include these
#     for interest in interests:
#         mapped = INTEREST_TO_CATEGORIES.get(interest.lower(), [])
#         categories.update(mapped)
#     return list(categories)


# def run(state: TravelPlanState) -> dict:
#     """
#     LangGraph node function: Find real places near the destination.

#     Reads: state["preferences"]["destination"], state["preferences"]["interests"]
#     Returns: {"places": dict}
#     """
#     prefs = state.get("preferences", {})
#     destination = prefs.get("destination", "")
#     interests = prefs.get("interests", [])

#     if not destination:
#         return {"places": {"error": "Destination not specified."}}

#     categories = _interests_to_categories(interests)

#     for attempt in range(MAX_RETRIES + 1):
#         try:
#             # Step 1: Geocode
#             logger.info(f"[Places Agent] Geocoding '{destination}' (attempt {attempt + 1})")
#             geo = geocode(destination)

#             if not geo:
#                 return {"places": {"error": f"Could not geocode '{destination}'."}}

#             lat, lon = geo["lat"], geo["lon"]
#             logger.info(f"[Places Agent] {destination} → ({lat:.4f}, {lon:.4f})")

#             # Step 2: Search for real places
#             logger.info(f"[Places Agent] Searching categories: {categories}")
#             places = search_places(lat, lon, categories=categories)

#             # Build a summary for the LLM prompt
#             summary_parts = []
#             for cat, items in places.items():
#                 if items:
#                     names = [p["name"] for p in items]
#                     summary_parts.append(f"{cat.title()}: {', '.join(names)}")

#             places["summary"] = "; ".join(summary_parts) if summary_parts else "No places found."
#             places["lat"] = lat
#             places["lon"] = lon

#             logger.info(f"[Places Agent] Found places across {len(places) - 2} categories")
#             return {"places": places}

#         except Exception as e:
#             logger.warning(f"[Places Agent] Attempt {attempt + 1} failed: {e}")
#             if attempt < MAX_RETRIES:
#                 time.sleep(2 ** attempt)
#             else:
#                 return {"places": {"error": f"Places search failed: {str(e)}"}}

#     return {"places": {"error": "Places search failed after retries."}}

import logging
import requests
import time
from app.models.schemas import TravelPlanState

logger = logging.getLogger("ai-trip-planner")

MAX_RETRIES = 2

INTEREST_TO_CATEGORIES = {
    "food": ["restaurant", "cafe"],
    "art": ["museum", "gallery"],
    "history": ["monument", "ruins"],
    "nature": ["park", "nature_reserve"],
    "shopping": ["mall"], 
    "nightlife": ["bar", "pub"],
}

def _interests_to_tags(interests: list[str]) -> list[str]:
    tags = {"hotel", "restaurant", "museum", "attraction"} # Base tags
    for interest in interests:
        mapped = INTEREST_TO_CATEGORIES.get(interest.lower(), [])
        tags.update(mapped)
    return list(tags)

def run(state: TravelPlanState) -> dict:
    prefs = state.get("preferences", {})
    destination = prefs.get("destination", "")
    interests = prefs.get("interests", [])

    if not destination:
        return {"places": {"error": "Destination not specified."}}

    categories = _interests_to_tags(interests)
    headers = {"User-Agent": "AITripPlanner/1.0 (test@example.com)"} # MANDATORY for OSM

    for attempt in range(MAX_RETRIES + 1):
        try:
            # 1. Geocode
            logger.info(f"[Places Agent] Geocoding '{destination}'")
            geo_url = f"https://nominatim.openstreetmap.org/search?q={destination}&format=json&limit=1"
            geo_resp = requests.get(geo_url, headers=headers, timeout=5)
            geo_data = geo_resp.json()

            if not geo_data:
                return {"places": {"error": f"Could not find coordinates for {destination}"}}

            lat = float(geo_data[0]["lat"])
            lon = float(geo_data[0]["lon"])

            # 2. Search Overpass (5km radius)
            logger.info(f"[Places Agent] Searching Overpass for {destination}...")
            overpass_url = "https://overpass-api.de/api/interpreter"
            
            # Build query string dynamically for nodes around the radius
            query_parts = []
            for cat in categories:
                # OSM uses tourism/amenity tags mostly
                query_parts.append(f'node["tourism"="{cat}"](around:5000,{lat},{lon});')
                query_parts.append(f'node["amenity"="{cat}"](around:5000,{lat},{lon});')
            
            overpass_query = f"""
            [out:json][timeout:10];
            (
              {''.join(query_parts)}
            );
            out top 15 tags;
            """
            
            op_resp = requests.post(overpass_url, data={"data": overpass_query}, timeout=15)
            op_resp.raise_for_status()
            elements = op_resp.json().get("elements", [])

            # Extract names
            found_places = [el["tags"].get("name") for el in elements if "tags" in el and "name" in el["tags"]]
            found_places = list(set(found_places))[:15] # Get 15 unique places

            summary = f"Real places found near {destination}: " + ", ".join(found_places) if found_places else "No specific places found."
            
            logger.info(f"[Places Agent] Found {len(found_places)} places.")
            
            return {
                "places": {
                    "summary": summary,
                    "lat": lat,
                    "lon": lon,
                    "raw_list": found_places
                }
            }

        except Exception as e:
            logger.warning(f"[Places Agent] Attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
            else:
                return {"places": {"error": f"Places search failed: {str(e)}"}}

    return {"places": {"error": "Failed after retries."}}