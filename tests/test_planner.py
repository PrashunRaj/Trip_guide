from app.services.planner import TravelPlannerService


def test_trip_planner_basic():
    planner = TravelPlannerService()
    workflow = planner.build_workflow()

    preferences = {
        "destination": "Paris",
        "budget": 1500,
        "interests": ["art", "food"],
        "dates": "2025-10-01 to 2025-10-03"
    }

    result = workflow.invoke({"preferences": preferences})

    assert "itinerary" in result
    assert isinstance(result["itinerary"], str)
    assert len(result["itinerary"]) > 0
