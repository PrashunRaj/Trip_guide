import streamlit as st

from app.services.planner import TravelPlannerService
from app.utils.logger import setup_logger


# ================================
# APP CONFIG
# ================================
st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

logger = setup_logger()
planner_service = TravelPlannerService()
workflow_app = planner_service.build_workflow()


# ================================
# SIDEBAR (INPUTS)
# ================================
with st.sidebar:
    st.header("✈️ Trip Preferences")

    destination = st.text_input(
        "Destination",
        placeholder="e.g. Paris",
        value="Paris"
    )

    dates = st.text_input(
        "Travel Dates",
        placeholder="YYYY-MM-DD to YYYY-MM-DD",
        value="2025-10-01 to 2025-10-03"
    )

    budget = st.number_input(
        "Total Budget (USD)",
        min_value=100,
        max_value=20000,
        step=100,
        value=1500
    )

    interests = st.multiselect(
        "Interests",
        options=[
            "art",
            "food",
            "history",
            "nature",
            "adventure",
            "shopping",
            "beach",
            "nightlife"
        ],
        default=["art", "food"]
    )

    generate_btn = st.button("🚀 Generate Itinerary")


# ================================
# MAIN CONTENT
# ================================
st.title("🌍 AI Travel Planner")
st.caption(
    "An intelligent travel assistant that creates personalized itineraries "
    "using live web search and AI reasoning."
)

st.divider()

if generate_btn:
    if not destination or not interests:
        st.warning("Please enter a destination and select at least one interest.")
    else:
        preferences = {
            "destination": destination,
            "budget": budget,
            "interests": interests,
            "dates": dates
        }

        with st.spinner("Planning your trip using AI… ✨"):
            try:
                result = workflow_app.invoke({"preferences": preferences})

                itinerary = result.get("itinerary", "No itinerary generated.")
                weather = result.get("weather", "No weather data available.")

                # ================================
                # OUTPUT
                # ================================
                st.subheader("📅 Your Personalized Itinerary")
                st.markdown(itinerary)

                st.divider()

                st.subheader("🌦️ Weather Overview")

                if isinstance(weather, dict):
                    st.subheader(f"🌦️ Weather in {weather.get('location', {}).get('name', 'your destination')}")
                    
                    # Create four columns for a dashboard layout
                    m1, m2, m3, m4 = st.columns(4)
                    
                    with m1:
                        st.metric("Temperature", f"{weather.get('temp_c')} °C")
                    with m2:
                        st.metric("Condition", weather.get('condition'))
                    with m3:
                        st.metric("Humidity", f"{weather.get('humidity')}%")
                    with m4:
                        st.metric("Wind Speed", f"{weather.get('wind_kph')} km/h")
                        
                    # Optional: Display the raw data in an expander for debugging
                    with st.expander("View Raw Data"):
                        st.json(weather)

                else:
                    st.write(weather)


            except Exception as e:
                logger.exception("Trip planning failed")
                st.error("❌ Something went wrong while planning your trip.")
                st.code(str(e))


# ================================
# FOOTER
# ================================
st.divider()
st.caption(
    "Built with ❤️ using Hugging Face Inference API, Tavily Web Search, and LangGraph."
)
