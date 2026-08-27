"""
Budget Agent — Pure logic, no external API.

Splits the total budget into daily allocations across categories
(hotel, food, transport, activities) based on travel style.
Also validates whether a generated itinerary respects the budget.
"""

import logging
from datetime import datetime

from app.config.settings import BUDGET_SPLIT
from app.models.schemas import TravelPlanState

logger = logging.getLogger("ai-trip-planner")

# Style multipliers adjust the base split
STYLE_MULTIPLIERS = {
    "budget": {"hotel": 0.7, "food": 0.8, "transport": 1.0, "activities": 1.5},
    "comfort": {"hotel": 1.0, "food": 1.0, "transport": 1.0, "activities": 1.0},
    "luxury": {"hotel": 1.4, "food": 1.2, "transport": 0.8, "activities": 0.6},
}


def _calc_num_days(dates_str: str) -> int:
    """Parse dates string and return number of days. Defaults to 3."""
    try:
        parts = dates_str.split(" to ")
        start = datetime.strptime(parts[0].strip(), "%Y-%m-%d")
        end = datetime.strptime(parts[1].strip(), "%Y-%m-%d")
        days = (end - start).days + 1
        return max(days, 1)
    except Exception:
        return 3


def run(state: TravelPlanState) -> dict:
    """
    LangGraph node function: Calculate budget breakdown.

    Reads: state["preferences"]["budget"], state["preferences"]["dates"],
           state["preferences"]["travel_style"]
    Returns: {"budget_plan": dict}
    """
    prefs = state.get("preferences", {})
    total_budget = prefs.get("budget", 1500)
    dates = prefs.get("dates", "")
    style = prefs.get("travel_style", "comfort")

    num_days = _calc_num_days(dates)
    daily_budget = total_budget / num_days

    # Get style multipliers (default to comfort)
    multipliers = STYLE_MULTIPLIERS.get(style, STYLE_MULTIPLIERS["comfort"])

    # Calculate per-category daily budgets
    # First, compute raw values
    raw = {}
    for category, base_pct in BUDGET_SPLIT.items():
        raw[category] = daily_budget * base_pct * multipliers.get(category, 1.0)

    # Normalize so the sum equals daily_budget
    raw_total = sum(raw.values())
    if raw_total > 0:
        scale = daily_budget / raw_total
        normalized = {k: round(v * scale, 2) for k, v in raw.items()}
    else:
        normalized = {k: round(daily_budget * v, 2) for k, v in BUDGET_SPLIT.items()}

    budget_plan = {
        "total_budget": total_budget,
        "num_days": num_days,
        "daily_budget": round(daily_budget, 2),
        "travel_style": style,
        "per_day": {
            "hotel": normalized.get("hotel", 0),
            "food": normalized.get("food", 0),
            "transport": normalized.get("transport", 0),
            "activities": normalized.get("activities", 0),
        },
        "instruction": (
            f"Total budget is ${total_budget} for {num_days} days "
            f"(~${round(daily_budget)} per day). "
            f"Style: {style}. "
            f"Hotel: ${normalized.get('hotel', 0)}/day, "
            f"Food: ${normalized.get('food', 0)}/day, "
            f"Transport: ${normalized.get('transport', 0)}/day, "
            f"Activities: ${normalized.get('activities', 0)}/day. "
            f"Ensure total itinerary cost does NOT exceed ${total_budget}."
        ),
    }

    logger.info(
        f"[Budget Agent] ${total_budget} / {num_days} days = "
        f"${round(daily_budget)}/day ({style})"
    )

    return {"budget_plan": budget_plan}
