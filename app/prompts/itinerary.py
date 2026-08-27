"""
All LLM prompt templates for the Travel Planner.

Centralizes every prompt used across the workflow so they can be
tuned in one place.
"""


def itinerary_prompt(
    destination: str,
    num_days: int,
    interests: list[str],
    budget_instruction: str,
    destination_info: str,
    weather_summary: str,
    places_summary: str,
    travel_style: str = "comfort",
    dietary_needs: str = "",
) -> str:
    """
    Build the master itinerary generation prompt.

    This prompt feeds ALL agent outputs to Gemini for final assembly.
    """
    diet_line = f"\n- Dietary needs/restrictions: {dietary_needs}" if dietary_needs else ""

    return f"""You are an expert travel planner. Generate a detailed {num_days}-day travel itinerary for {destination}.

## Traveler Profile
- Travel style: {travel_style}
- Interests: {', '.join(interests)}
- {budget_instruction}{diet_line}

## Destination Research
{destination_info}

## Weather Forecast
{weather_summary}

## Real Places to Include
Use these REAL place names in your itinerary (from OpenStreetMap):
{places_summary}

## Output Format
Generate a day-by-day itinerary in Markdown using this structure:

### Day X: [Theme for the day]

**Morning**
- Activity at [Real Place Name] — ~$XX
- Breakfast at [Real Restaurant Name] — ~$XX

**Afternoon**
- Activity at [Real Place Name] — ~$XX
- Lunch at [Real Restaurant Name] — ~$XX

**Evening**
- Activity — ~$XX
- Dinner at [Real Restaurant Name] — ~$XX

**Daily Total: ~$XX**

---

### Trip Summary
- Total estimated cost: $XXX
- Key highlights: ...

## Rules
1. Use REAL place names from the list above whenever possible
2. Each activity must have an estimated cost
3. Daily totals must be shown
4. Total trip cost must NOT exceed the budget
5. Factor in weather conditions (suggest indoor activities on rainy days)
6. Output ONLY the itinerary in Markdown, no preamble or explanation
"""


def weather_summary_text(weather_data: dict) -> str:
    """Convert structured weather data into a text summary for the prompt."""
    if not weather_data or "error" in weather_data:
        return "Weather data unavailable."

    daily = weather_data.get("daily", [])
    if not daily:
        return "No daily forecast available."

    location = weather_data.get("location", "destination")
    parts = [f"Weather forecast for {location}:"]

    for day in daily:
        parts.append(
            f"- {day.get('date', '?')}: "
            f"{day.get('temp_min', '?')}°C to {day.get('temp_max', '?')}°C, "
            f"{day.get('weather_description', 'Unknown')}, "
            f"precipitation: {day.get('precipitation_mm', 0)}mm, "
            f"wind: {day.get('wind_speed_max', 0)} km/h"
        )

    return "\n".join(parts)


def places_summary_text(places: dict) -> str:
    """Convert places dict into a text summary for the prompt."""
    if not places or "error" in places:
        return "No real place data available."

    summary = places.get("summary", "")
    if summary and summary != "No places found.":
        return summary

    parts = []
    for category in ["hotels", "restaurants", "attractions", "cafes", "nightlife"]:
        items = places.get(category, [])
        if items:
            names = [p["name"] for p in items if isinstance(p, dict)]
            if names:
                parts.append(f"{category.title()}: {', '.join(names)}")

    return "; ".join(parts) if parts else "No real place data available."
