"""
User Memory module — Higher-level memory operations for the LangGraph workflow.

This is the 'memory_node' in the LangGraph graph. It saves preferences
and the completed itinerary to SQLite after validation passes.
"""

import logging
import json

from app.memory.memory_db import init_db, save_preferences, save_trip
from app.models.schemas import TravelPlanState

logger = logging.getLogger("ai-trip-planner")

# Initialize DB tables on import
init_db()


def run(state: TravelPlanState) -> dict:
    """
    LangGraph node function: Save trip data to SQLite.

    Reads: state["preferences"], state["itinerary"], state["weather_data"]
    Returns: {"saved": True}
    """
    prefs = state.get("preferences", {})
    itinerary = state.get("itinerary", "")
    weather_data = state.get("weather_data", {})
    user_name = state.get("user_name", "default")

    try:
        # Save preferences for auto-fill
        save_preferences(
            user_name=user_name,
            destination=prefs.get("destination", ""),
            budget=prefs.get("budget", 1500),
            interests=prefs.get("interests", []),
            travel_style=prefs.get("travel_style", "comfort"),
            dietary_needs=prefs.get("dietary_needs", ""),
            dates=prefs.get("dates", ""),
        )

        # Build a short weather summary for storage
        weather_summary = ""
        if isinstance(weather_data, dict) and "daily" in weather_data:
            daily = weather_data["daily"]
            parts = []
            for d in daily[:3]:  # First 3 days
                parts.append(
                    f"{d.get('date', '?')}: {d.get('temp_min', '?')}–{d.get('temp_max', '?')}°C, "
                    f"{d.get('weather_description', '?')}"
                )
            weather_summary = "; ".join(parts)
        elif isinstance(weather_data, dict):
            weather_summary = json.dumps(weather_data)

        # Save the trip
        save_trip(
            user_name=user_name,
            destination=prefs.get("destination", ""),
            dates=prefs.get("dates", ""),
            budget=prefs.get("budget", 1500),
            travel_style=prefs.get("travel_style", "comfort"),
            itinerary=itinerary,
            weather_summary=weather_summary,
        )

        logger.info(f"[Memory Node] Trip saved for user '{user_name}'")
        return {"saved": True}

    except Exception as e:
        logger.error(f"[Memory Node] Failed to save: {e}")
        return {"saved": False}
