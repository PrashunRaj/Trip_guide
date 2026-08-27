# """
# Weather Agent — Uses Open-Meteo API (FREE, no key) for weather forecasts.

# Flow:
#   1. Parse travel dates from preferences
#   2. Geocode destination → lat/lon
#   3. Fetch per-day weather forecast
#   4. Return structured weather dict
# """

# import logging
# import time
# from datetime import datetime

# from app.api.open_meteo import get_full_weather
# from app.models.schemas import TravelPlanState

# logger = logging.getLogger("ai-trip-planner")

# MAX_RETRIES = 2


# def _parse_dates(dates_str: str) -> tuple[str, str]:
#     """
#     Parse 'YYYY-MM-DD to YYYY-MM-DD' into (start_date, end_date).
#     Falls back to today + 5 days if parsing fails.
#     """
#     try:
#         parts = dates_str.split(" to ")
#         start = parts[0].strip()
#         end = parts[1].strip()
#         # Validate format
#         datetime.strptime(start, "%Y-%m-%d")
#         datetime.strptime(end, "%Y-%m-%d")
#         return start, end
#     except Exception:
#         today = datetime.now()
#         start = today.strftime("%Y-%m-%d")
#         from datetime import timedelta
#         end = (today + timedelta(days=4)).strftime("%Y-%m-%d")
#         return start, end


# def run(state: TravelPlanState) -> dict:
#     """
#     LangGraph node function: Fetch weather forecast via Open-Meteo.

#     Reads: state["preferences"]["destination"], state["preferences"]["dates"]
#     Returns: {"weather_data": dict}
#     """
#     prefs = state.get("preferences", {})
#     destination = prefs.get("destination", "")
#     dates = prefs.get("dates", "")

#     if not destination:
#         return {"weather_data": {"error": "Destination not specified."}}

#     start_date, end_date = _parse_dates(dates)

#     # Retry loop
#     for attempt in range(MAX_RETRIES + 1):
#         try:
#             logger.info(
#                 f"[Weather Agent] Fetching weather for '{destination}' "
#                 f"({start_date} to {end_date}), attempt {attempt + 1}"
#             )

#             result = get_full_weather(destination, start_date, end_date)

#             if "error" in result:
#                 logger.warning(f"[Weather Agent] {result['error']}")
#                 if attempt < MAX_RETRIES:
#                     time.sleep(2 ** attempt)
#                     continue
#                 return {"weather_data": result}

#             logger.info(f"[Weather Agent] Got {len(result.get('daily', []))} days of forecast")
#             return {"weather_data": result}

#         except Exception as e:
#             logger.warning(f"[Weather Agent] Attempt {attempt + 1} failed: {e}")
#             if attempt < MAX_RETRIES:
#                 time.sleep(2 ** attempt)
#             else:
#                 return {"weather_data": {"error": f"Weather fetch failed: {str(e)}"}}

#     return {"weather_data": {"error": "Weather fetch failed after retries."}}


# import logging
# import requests
# import time
# from datetime import datetime, timedelta
# from app.models.schemas import TravelPlanState

# logger = logging.getLogger("ai-trip-planner")

# MAX_RETRIES = 2

# def _parse_dates(dates_str: str) -> tuple[str, str]:
#     """Parse 'YYYY-MM-DD to YYYY-MM-DD'. Falls back to today + 5 days."""
#     try:
#         parts = dates_str.split(" to ")
#         return parts[0].strip(), parts[1].strip()
#     except Exception:
#         today = datetime.now()
#         start = today.strftime("%Y-%m-%d")
#         end = (today + timedelta(days=4)).strftime("%Y-%m-%d")
#         return start, end

# def run(state: TravelPlanState) -> dict:
#     """Fetches real weather using coordinates."""
#     prefs = state.get("preferences", {})
#     destination = prefs.get("destination", "")
#     dates = prefs.get("dates", "")

#     if not destination:
#         return {"weather_data": {"error": "Destination not specified."}}

#     start_date, end_date = _parse_dates(dates)
    
#     # 1. Get Lat/Lon (Try from places state first, otherwise geocode)
#     places = state.get("places", {})
#     lat = places.get("lat")
#     lon = places.get("lon")

#     if not lat or not lon:
#         try:
#             # Fallback geocoding if Places node didn't run first
#             geo_url = f"https://nominatim.openstreetmap.org/search?q={destination}&format=json&limit=1"
#             headers = {"User-Agent": "AITripPlanner/1.0 (contact@example.com)"}
#             geo_data = requests.get(geo_url, headers=headers, timeout=5).json()
#             if not geo_data:
#                 return {"weather_data": {"error": "Could not geocode destination for weather."}}
#             lat, lon = float(geo_data[0]["lat"]), float(geo_data[0]["lon"])
#         except Exception as e:
#             return {"weather_data": {"error": f"Geocoding failed: {str(e)}"}}

#     # 2. Fetch Weather from Open-Meteo
#     for attempt in range(MAX_RETRIES + 1):
#         try:
#             logger.info(f"[Weather Agent] Fetching for ({lat}, {lon}) dates {start_date} to {end_date}")
#             weather_url = "https://api.open-meteo.com/v1/forecast"
#             params = {
#                 "latitude": lat,
#                 "longitude": lon,
#                 "start_date": start_date,
#                 "end_date": end_date,
#                 "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"],
#                 "timezone": "auto"
#             }
            
#             resp = requests.get(weather_url, params=params, timeout=5)
#             resp.raise_for_status()
#             data = resp.json().get("daily", {})

#             # Format nicely for the LLM
#             summary = []
#             for i, date in enumerate(data.get("time", [])):
#                 t_max = data["temperature_2m_max"][i]
#                 t_min = data["temperature_2m_min"][i]
#                 rain = data["precipitation_probability_max"][i]
#                 summary.append(f"{date}: High {t_max}°C, Low {t_min}°C, Rain Prob {rain}%")

#             result_str = " | ".join(summary)
#             logger.info(f"[Weather Agent] Successfully fetched {len(summary)} days of weather.")
#             return {"weather_data": {"summary": result_str, "raw": data}}

#         except Exception as e:
#             logger.warning(f"[Weather Agent] Attempt {attempt + 1} failed: {e}")
#             if attempt < MAX_RETRIES:
#                 time.sleep(2 ** attempt)
#             else:
#                 return {"weather_data": {"error": f"Weather fetch failed: {str(e)}"}}


import logging
import requests
import time
from datetime import datetime, timedelta
from app.models.schemas import TravelPlanState

logger = logging.getLogger("ai-trip-planner")

MAX_RETRIES = 2


def _parse_dates(dates_str: str) -> tuple[str, str]:
    """Parse 'YYYY-MM-DD to YYYY-MM-DD'. Falls back to today + 5 days."""
    try:
        parts = dates_str.split(" to ")
        return parts[0].strip(), parts[1].strip()
    except Exception:
        today = datetime.now()
        start = today.strftime("%Y-%m-%d")
        end = (today + timedelta(days=4)).strftime("%Y-%m-%d")
        return start, end


def _get_weather_desc(code: int) -> str:
    """Map WMO weather interpretation codes to readable descriptions."""
    wmo_codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snow fall",
        73: "Moderate snow fall",
        75: "Heavy snow fall",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return wmo_codes.get(code, "Partly cloudy")


def run(state: TravelPlanState) -> dict:
    """Fetches real weather using coordinates from Open-Meteo."""
    prefs = state.get("preferences", {})
    destination = prefs.get("destination", "")
    dates = prefs.get("dates", "")

    if not destination:
        return {"weather_data": {"error": "Destination not specified."}}

    start_date, end_date = _parse_dates(dates)

    # 1. Geocode destination using Open-Meteo Geocoding API
    places = state.get("places", {})
    lat = places.get("lat")
    lon = places.get("lon")

    if not lat or not lon:
        try:
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={destination}&count=1&format=json"
            geo_resp = requests.get(geo_url, timeout=5)
            geo_resp.raise_for_status()
            geo_data = geo_resp.json()

            if "results" not in geo_data or not geo_data["results"]:
                return {"weather_data": {"error": f"Could not find coordinates for '{destination}'."}}

            lat = float(geo_data["results"][0]["latitude"])
            lon = float(geo_data["results"][0]["longitude"])
            logger.info(f"[Weather Agent] Geocoded '{destination}' to ({lat:.4f}, {lon:.4f})")
        except Exception as e:
            logger.warning(f"[Weather Agent] Geocoding failed: {e}")
            return {"weather_data": {"error": f"Geocoding failed: {str(e)}"}}

    # 2. Fetch forecast from Open-Meteo
    for attempt in range(MAX_RETRIES + 1):
        try:
            logger.info(
                f"[Weather Agent] Fetching weather for '{destination}' ({lat:.4f}, {lon:.4f}) "
                f"from {start_date} to {end_date} (attempt {attempt + 1})"
            )
            weather_url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": lat,
                "longitude": lon,
                "start_date": start_date,
                "end_date": end_date,
                "daily": [
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_sum",
                    "weathercode",
                ],
                "timezone": "auto",
            }

            resp = requests.get(weather_url, params=params, timeout=5)
            resp.raise_for_status()
            data = resp.json().get("daily", {})

            summary = []
            daily_list = []

            for i, date in enumerate(data.get("time", [])):
                t_max = data["temperature_2m_max"][i]
                t_min = data["temperature_2m_min"][i]
                precip = data["precipitation_sum"][i]
                wcode = data["weathercode"][i]
                desc = _get_weather_desc(wcode)

                # Structure expected by the Streamlit cards
                daily_list.append({
                    "date": date,
                    "temp_max": t_max,
                    "temp_min": t_min,
                    "precipitation_mm": precip,
                    "weather_description": desc,
                })

                # Summary text for the LLM prompt
                summary.append(f"{date}: High {t_max}°C, Low {t_min}°C, {desc}, Rain: {precip}mm")

            result_str = " | ".join(summary)
            logger.info(f"[Weather Agent] Successfully fetched {len(daily_list)} days of forecast")

            return {
                "weather_data": {
                    "summary": result_str,
                    "raw": data,
                    "daily": daily_list,
                    "location": destination,
                }
            }

        except Exception as e:
            logger.warning(f"[Weather Agent] Attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
            else:
                return {"weather_data": {"error": f"Weather fetch failed: {str(e)}"}}

    return {"weather_data": {"error": "Weather fetch failed after retries."}}