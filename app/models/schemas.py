"""
Shared data schemas for the multi-agent Travel Planner.

- TravelPlanState: The LangGraph state that flows through every node.
- Pydantic models: For structured API responses and validation.
"""

from __future__ import annotations

from typing import TypedDict, Optional
from pydantic import BaseModel, Field


# ============================================================
# LangGraph State (flows between every node)
# ============================================================
class TravelPlanState(TypedDict, total=False):
    """Master state object carried through the LangGraph workflow."""

    # ---- Inputs ----
    preferences: dict                # User preferences from UI
    user_name: str                   # Optional user name for memory

    # ---- Agent outputs ----
    destination_info: str            # From destination_agent (Tavily)
    weather_data: dict               # From weather_agent (Open-Meteo)
    budget_plan: dict                # From budget_agent (logic)
    places: dict                     # From places_agent (Overpass)

    # ---- Planner output ----
    itinerary: str                   # Markdown itinerary from LLM

    # ---- Validator ----
    is_valid: bool                   # Whether itinerary passed validation
    validation_errors: list          # List of validation issues
    retry_count: int                 # Number of planner retries so far

    # ---- Memory ----
    saved: bool                      # Whether trip was saved to DB


# ============================================================
# Pydantic models for structured data
# ============================================================
class UserPreferences(BaseModel):
    """Structured user input from the Streamlit UI."""

    destination: str
    dates: str = ""
    budget: int = 1500
    interests: list[str] = Field(default_factory=list)
    travel_style: str = "comfort"       # budget / comfort / luxury
    dietary_needs: str = ""             # e.g. "vegetarian, no peanuts"


class DailyWeather(BaseModel):
    """Single day's weather forecast from Open-Meteo."""

    date: str
    temp_min: float
    temp_max: float
    precipitation_mm: float
    wind_speed_max: float
    weather_description: str = ""


class WeatherForecast(BaseModel):
    """Multi-day weather forecast for the destination."""

    location: str
    latitude: float
    longitude: float
    daily: list[DailyWeather] = Field(default_factory=list)


class BudgetBreakdown(BaseModel):
    """Budget allocation across categories."""

    total_budget: int
    num_days: int
    daily_budget: float
    hotel_per_day: float
    food_per_day: float
    transport_per_day: float
    activities_per_day: float
    travel_style: str = "comfort"


class PlaceInfo(BaseModel):
    """A real place from OpenStreetMap."""

    name: str
    category: str = ""           # hotel, restaurant, attraction, etc.
    latitude: float = 0.0
    longitude: float = 0.0


class ValidationResult(BaseModel):
    """Result of itinerary validation."""

    is_valid: bool = False
    errors: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
