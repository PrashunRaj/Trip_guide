"""
Open-Meteo API client — FREE weather forecast, no API key needed.

Strategy:
  - If dates are within 16 days of today → use Forecast API
  - If dates are in the past → use Historical Archive API
  - If dates are too far in future → use Archive API with last year's same dates
"""

import logging
import requests
from datetime import datetime, timedelta

from app.config.settings import OPEN_METEO_FORECAST_URL, OPEN_METEO_GEOCODE_URL

logger = logging.getLogger("ai-trip-planner")

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

DAILY_PARAMS = "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,weather_code"

WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def geocode_city(city_name: str) -> dict | None:
    """Geocode a city name to lat/lon using Open-Meteo's geocoding API."""
    try:
        resp = requests.get(
            OPEN_METEO_GEOCODE_URL,
            params={"name": city_name, "count": 1, "language": "en"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        if not results:
            return None
        r = results[0]
        return {
            "name": r.get("name", city_name),
            "latitude": r["latitude"],
            "longitude": r["longitude"],
            "country": r.get("country", ""),
        }
    except Exception as e:
        logger.error(f"Geocoding failed for '{city_name}': {e}")
        return None


def _resolve_dates(start_date: str, end_date: str) -> tuple[str, str, str]:
    """
    Decide which API to use and adjust dates if needed.

    Returns: (api_url, adjusted_start, adjusted_end)
    """
    today = datetime.now().date()

    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        # Can't parse dates — use today + 3 days with forecast
        s = today.strftime("%Y-%m-%d")
        e = (today + timedelta(days=3)).strftime("%Y-%m-%d")
        return OPEN_METEO_FORECAST_URL, s, e

    max_forecast_date = today + timedelta(days=15)

    if end_dt <= today:
        # Entirely in the past → use archive
        logger.info(f"[Weather] Dates in past → using archive API")
        return OPEN_METEO_ARCHIVE_URL, start_date, end_date

    elif start_dt <= max_forecast_date and end_dt <= max_forecast_date:
        # Within forecast window → use forecast
        logger.info(f"[Weather] Dates within forecast range → using forecast API")
        return OPEN_METEO_FORECAST_URL, start_date, end_date

    else:
        # Too far in future → use last year's same dates from archive
        last_year_start = start_dt.replace(year=start_dt.year - 1)
        last_year_end = end_dt.replace(year=end_dt.year - 1)
        logger.info(
            f"[Weather] Dates too far in future → using archive with "
            f"{last_year_start} to {last_year_end}"
        )
        return (
            OPEN_METEO_ARCHIVE_URL,
            last_year_start.strftime("%Y-%m-%d"),
            last_year_end.strftime("%Y-%m-%d"),
        )


def _parse_daily_response(data: dict) -> list[dict]:
    """Parse the daily data from Open-Meteo response into a clean list."""
    daily = data.get("daily", {})
    dates = daily.get("time", [])
    temp_maxs = daily.get("temperature_2m_max", [])
    temp_mins = daily.get("temperature_2m_min", [])
    precips = daily.get("precipitation_sum", [])
    winds = daily.get("wind_speed_10m_max", [])
    codes = daily.get("weather_code", [])

    forecast = []
    for i in range(len(dates)):
        code = codes[i] if i < len(codes) else 0
        forecast.append({
            "date": dates[i],
            "temp_min": round(temp_mins[i], 1) if i < len(temp_mins) and temp_mins[i] is not None else 0,
            "temp_max": round(temp_maxs[i], 1) if i < len(temp_maxs) and temp_maxs[i] is not None else 0,
            "precipitation_mm": round(precips[i], 1) if i < len(precips) and precips[i] is not None else 0,
            "wind_speed_max": round(winds[i], 1) if i < len(winds) and winds[i] is not None else 0,
            "weather_description": WMO_CODES.get(code, f"Code {code}"),
        })

    return forecast


def fetch_weather_forecast(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
) -> list[dict]:
    """Fetch daily weather from Open-Meteo (auto-selects forecast vs archive)."""
    api_url, adj_start, adj_end = _resolve_dates(start_date, end_date)

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": DAILY_PARAMS,
        "start_date": adj_start,
        "end_date": adj_end,
        "timezone": "auto",
    }

    logger.info(f"[Weather] GET {api_url} | {adj_start} to {adj_end}")

    try:
        resp = requests.get(api_url, params=params, timeout=15)
        resp.raise_for_status()
        return _parse_daily_response(resp.json())
    except Exception as e:
        logger.error(f"[Weather] Primary request failed: {e}")

    # Fallback: if forecast failed, try archive with last year
    if api_url == OPEN_METEO_FORECAST_URL:
        try:
            logger.info("[Weather] Falling back to archive API with last year's dates")
            try:
                s = datetime.strptime(start_date, "%Y-%m-%d").date()
                e = datetime.strptime(end_date, "%Y-%m-%d").date()
                fb_start = s.replace(year=s.year - 1).strftime("%Y-%m-%d")
                fb_end = e.replace(year=e.year - 1).strftime("%Y-%m-%d")
            except Exception:
                fb_start = adj_start
                fb_end = adj_end

            params["start_date"] = fb_start
            params["end_date"] = fb_end

            resp = requests.get(OPEN_METEO_ARCHIVE_URL, params=params, timeout=15)
            resp.raise_for_status()
            return _parse_daily_response(resp.json())
        except Exception as e2:
            logger.error(f"[Weather] Archive fallback also failed: {e2}")

    return []


def get_full_weather(city: str, start_date: str, end_date: str) -> dict:
    """High-level: geocode + fetch weather in one call."""
    geo = geocode_city(city)
    if not geo:
        return {"error": f"Could not find coordinates for '{city}'."}

    forecast = fetch_weather_forecast(
        geo["latitude"], geo["longitude"], start_date, end_date
    )
    if not forecast:
        return {"error": f"Could not fetch weather for '{city}'."}

    return {
        "location": geo["name"],
        "country": geo.get("country", ""),
        "latitude": geo["latitude"],
        "longitude": geo["longitude"],
        "daily": forecast,
    }
