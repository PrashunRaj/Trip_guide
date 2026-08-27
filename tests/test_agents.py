"""
Unit tests for individual agents.

Tests each agent independently with mock state data.
"""

from app.agents import destination_agent, weather_agent, budget_agent, places_agent


def test_budget_agent():
    """Budget agent is pure logic — no API calls needed."""
    state = {
        "preferences": {
            "destination": "Paris",
            "budget": 3000,
            "dates": "2025-10-01 to 2025-10-05",
            "travel_style": "comfort",
            "interests": ["art", "food"],
        }
    }

    result = budget_agent.run(state)

    assert "budget_plan" in result
    plan = result["budget_plan"]

    assert plan["total_budget"] == 3000
    assert plan["num_days"] == 5
    assert plan["daily_budget"] == 600.0
    assert "per_day" in plan
    assert "hotel" in plan["per_day"]
    assert "food" in plan["per_day"]
    assert "transport" in plan["per_day"]
    assert "activities" in plan["per_day"]

    # Verify daily allocations sum to daily budget
    per_day = plan["per_day"]
    total_daily = sum(per_day.values())
    assert abs(total_daily - plan["daily_budget"]) < 1.0  # Allow rounding

    print(f"✅ Budget agent test passed: {plan}")


def test_budget_agent_styles():
    """Test budget agent with different travel styles."""
    for style in ["budget", "comfort", "luxury"]:
        state = {
            "preferences": {
                "budget": 2000,
                "dates": "2025-10-01 to 2025-10-04",
                "travel_style": style,
            }
        }
        result = budget_agent.run(state)
        plan = result["budget_plan"]
        assert plan["travel_style"] == style
        print(f"  ✅ Style '{style}': hotel=${plan['per_day']['hotel']}/day")

    print("✅ Budget styles test passed")


def test_weather_agent_missing_destination():
    """Weather agent should handle missing destination gracefully."""
    state = {"preferences": {"destination": "", "dates": ""}}
    result = weather_agent.run(state)
    assert "weather_data" in result
    assert "error" in result["weather_data"]
    print("✅ Weather agent (missing destination) test passed")


def test_destination_agent_missing_destination():
    """Destination agent should handle missing destination."""
    state = {"preferences": {"destination": "", "interests": []}}
    result = destination_agent.run(state)
    assert "destination_info" in result
    assert "not specified" in result["destination_info"].lower()
    print("✅ Destination agent (missing destination) test passed")


def test_places_agent_missing_destination():
    """Places agent should handle missing destination."""
    state = {"preferences": {"destination": "", "interests": []}}
    result = places_agent.run(state)
    assert "places" in result
    assert "error" in result["places"]
    print("✅ Places agent (missing destination) test passed")


if __name__ == "__main__":
    test_budget_agent()
    test_budget_agent_styles()
    test_weather_agent_missing_destination()
    test_destination_agent_missing_destination()
    test_places_agent_missing_destination()
    print("\n🎉 All agent tests passed!")
