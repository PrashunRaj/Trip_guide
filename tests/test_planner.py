"""
Tests for the multi-agent Travel Planner workflow.
"""

from app.services.planner import TravelPlannerService


def test_trip_planner_full_workflow():
    """End-to-end test: runs the full multi-agent workflow."""
    planner = TravelPlannerService()
    workflow = planner.build_workflow()

    preferences = {
        "destination": "Paris",
        "budget": 1500,
        "interests": ["art", "food"],
        "dates": "2025-10-01 to 2025-10-03",
        "travel_style": "comfort",
        "dietary_needs": "",
    }

    result = workflow.invoke({
        "preferences": preferences,
        "user_name": "test_user",
    })

    # Core assertions
    assert "itinerary" in result
    assert isinstance(result["itinerary"], str)
    assert len(result["itinerary"]) > 100

    # Weather data should be present
    assert "weather_data" in result
    assert isinstance(result["weather_data"], dict)

    # Budget plan should be present
    assert "budget_plan" in result
    assert isinstance(result["budget_plan"], dict)
    assert "per_day" in result["budget_plan"]

    # Places should be present
    assert "places" in result
    assert isinstance(result["places"], dict)

    # Validation should have run
    assert "is_valid" in result

    # Memory should have saved
    assert result.get("saved") is True

    print("✅ Full workflow test passed!")
    print(f"   Itinerary length: {len(result['itinerary'])} chars")
    print(f"   Valid: {result.get('is_valid')}")
    print(f"   Retries: {result.get('retry_count', 0)}")


if __name__ == "__main__":
    test_trip_planner_full_workflow()
