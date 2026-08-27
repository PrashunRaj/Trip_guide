"""
AI Travel Planner — Streamlit UI (Premium Design)

Features:
  - Custom CSS styling for a polished, professional look
  - Sidebar: preferences form with travel style, dietary needs, memory auto-fill
  - Main area: step-by-step progress, styled itinerary, weather cards, budget chart
  - History tab: past itineraries from SQLite
  - Export: download as text or PDF
"""

import streamlit as st
import json

from app.services.planner import TravelPlannerService
from app.memory.memory_db import init_db, load_preferences, load_trip_history
from app.utils.logger import setup_logger
from app.utils.export import export_as_text, export_as_pdf

# ================================
# APP CONFIG
# ================================
st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

logger = setup_logger()
init_db()


# ================================
# CUSTOM CSS — Premium Styling
# ================================
st.markdown("""
<style>
    /* ---- Google Font ---- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ---- Main background ---- */
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #1a1a3e 40%, #24243e 100%);
    }

    /* ---- Sidebar ---- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e1e3f 0%, #15152d 100%);
        border-right: 1px solid rgba(255,255,255,0.06);
    }

    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown label {
        color: #c8c8e0 !important;
    }

    /* ---- Hero Section ---- */
    .hero-title {
        font-size: 2.6rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
        letter-spacing: -0.5px;
    }

    .hero-subtitle {
        font-size: 1rem;
        color: #9898c8;
        margin-bottom: 1.5rem;
        line-height: 1.6;
    }

    /* ---- Glass Card ---- */
    .glass-card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1.2rem;
        backdrop-filter: blur(10px);
    }

    .glass-card-accent {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.08) 0%, rgba(118, 75, 162, 0.08) 100%);
        border: 1px solid rgba(102, 126, 234, 0.15);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1.2rem;
    }

    /* ---- Section Headers ---- */
    .section-header {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        margin-bottom: 1rem;
    }

    .section-icon {
        font-size: 1.6rem;
        width: 42px;
        height: 42px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .section-icon.blue { background: rgba(102, 126, 234, 0.15); }
    .section-icon.orange { background: rgba(255, 107, 53, 0.15); }
    .section-icon.green { background: rgba(46, 204, 113, 0.15); }
    .section-icon.purple { background: rgba(155, 89, 182, 0.15); }
    .section-icon.red { background: rgba(231, 76, 60, 0.15); }

    .section-title {
        font-size: 1.35rem;
        font-weight: 600;
        color: #e8e8ff;
        margin: 0;
    }

    .section-desc {
        font-size: 0.82rem;
        color: #8888b0;
        margin: 0;
    }

    /* ---- Weather Card ---- */
    .weather-card {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 14px;
        padding: 1rem 0.8rem;
        text-align: center;
        transition: transform 0.2s, border-color 0.2s;
    }

    .weather-card:hover {
        transform: translateY(-3px);
        border-color: rgba(102, 126, 234, 0.3);
    }

    .weather-date {
        font-size: 0.78rem;
        color: #8888b0;
        font-weight: 500;
        margin-bottom: 0.4rem;
    }

    .weather-emoji {
        font-size: 2rem;
        margin: 0.3rem 0;
    }

    .weather-temp {
        font-size: 1.3rem;
        font-weight: 600;
        color: #e8e8ff;
    }

    .weather-low {
        font-size: 0.78rem;
        color: #7878a0;
    }

    .weather-desc {
        font-size: 0.72rem;
        color: #9898c0;
        margin-top: 0.3rem;
    }

    .weather-precip {
        font-size: 0.7rem;
        color: #6ea8fe;
        margin-top: 0.2rem;
    }

    /* ---- Budget Card ---- */
    .budget-metric {
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
    }

    .budget-label {
        font-size: 0.75rem;
        color: #8888b0;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.3rem;
    }

    .budget-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #2ecc71;
    }

    .budget-value.blue { color: #667eea; }
    .budget-value.orange { color: #f39c12; }
    .budget-value.purple { color: #9b59b6; }

    /* ---- Agent Pipeline ---- */
    .pipeline-step {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 10px;
        padding: 0.5rem 0.9rem;
        font-size: 0.82rem;
        color: #c8c8e0;
        transition: all 0.3s;
    }

    .pipeline-step.active {
        border-color: rgba(255, 165, 0, 0.4);
        background: rgba(255, 165, 0, 0.08);
        color: #ffb347;
    }

    .pipeline-step.done {
        border-color: rgba(46, 204, 113, 0.3);
        background: rgba(46, 204, 113, 0.08);
        color: #2ecc71;
    }

    /* ---- Places Tags ---- */
    .place-tag {
        display: inline-block;
        background: rgba(102, 126, 234, 0.1);
        border: 1px solid rgba(102, 126, 234, 0.2);
        border-radius: 20px;
        padding: 0.3rem 0.8rem;
        font-size: 0.8rem;
        color: #a0b4ff;
        margin: 0.2rem;
    }

    /* ---- Itinerary Day Block ---- */
    .day-block {
        background: rgba(255,255,255,0.03);
        border-left: 3px solid #667eea;
        border-radius: 0 12px 12px 0;
        padding: 1.2rem 1.5rem;
        margin-bottom: 1rem;
    }

    .day-block h3 {
        color: #c8c8ff;
        margin-top: 0;
    }

    /* ---- Validation Badge ---- */
    .badge {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    .badge.success {
        background: rgba(46, 204, 113, 0.12);
        border: 1px solid rgba(46, 204, 113, 0.25);
        color: #2ecc71;
    }

    .badge.warning {
        background: rgba(241, 196, 15, 0.12);
        border: 1px solid rgba(241, 196, 15, 0.25);
        color: #f1c40f;
    }

    /* ---- Divider ---- */
    .styled-divider {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(102,126,234,0.3), transparent);
        margin: 2rem 0;
    }

    /* ---- Architecture Table ---- */
    .arch-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,0.07);
    }

    .arch-table th {
        background: rgba(102, 126, 234, 0.12);
        color: #c8c8ff;
        padding: 0.7rem 1rem;
        text-align: left;
        font-weight: 600;
        font-size: 0.82rem;
    }

    .arch-table td {
        padding: 0.6rem 1rem;
        color: #b0b0d0;
        font-size: 0.82rem;
        border-bottom: 1px solid rgba(255,255,255,0.04);
    }

    .arch-table tr:last-child td { border-bottom: none; }
    .arch-table tr:hover td { background: rgba(255,255,255,0.02); }

    /* ---- Download buttons ---- */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        transition: all 0.3s !important;
    }

    .stDownloadButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.3) !important;
    }

    /* ---- Primary button ---- */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.2rem !important;
        font-size: 1rem !important;
    }

    /* ---- Hide default Streamlit ---- */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }

    /* ---- History expander ---- */
    .stExpander {
        border: 1px solid rgba(255,255,255,0.06) !important;
        border-radius: 12px !important;
        background: rgba(255,255,255,0.02) !important;
    }
</style>
""", unsafe_allow_html=True)


# ================================
# CACHED PLANNER
# ================================
@st.cache_resource
def get_planner():
    service = TravelPlannerService()
    return service, service.build_workflow()

planner_service, workflow_app = get_planner()

# Load saved preferences
saved_prefs = load_preferences("default")


# ================================
# SIDEBAR
# ================================
with st.sidebar:
    st.markdown("### ✈️ Trip Preferences")

    tab_prefs, tab_history = st.tabs(["🎯 New Trip", "📜 History"])

    with tab_prefs:
        user_name = st.text_input(
            "Your Name",
            value="Traveler",
            placeholder="e.g. Prashun",
            key="user_name",
        )

        destination = st.text_input(
            "Destination",
            value=saved_prefs.get("destination", "Paris") if saved_prefs else "Paris",
            placeholder="e.g. Paris, Tokyo, New York",
        )

        dates = st.text_input(
            "Travel Dates",
            value=saved_prefs.get("dates", "2025-10-01 to 2025-10-03") if saved_prefs else "2025-10-01 to 2025-10-03",
            placeholder="YYYY-MM-DD to YYYY-MM-DD",
        )

        budget = st.number_input(
            "Total Budget (USD)",
            min_value=100,
            max_value=50000,
            step=100,
            value=saved_prefs.get("budget", 1500) if saved_prefs else 1500,
        )

        travel_style = st.selectbox(
            "Travel Style",
            options=["budget", "comfort", "luxury"],
            index=["budget", "comfort", "luxury"].index(
                saved_prefs.get("travel_style", "comfort") if saved_prefs else "comfort"
            ),
        )

        interests = st.multiselect(
            "Interests",
            options=["art", "food", "history", "nature", "adventure", "shopping", "beach", "nightlife"],
            default=saved_prefs.get("interests", ["art", "food"]) if saved_prefs else ["art", "food"],
        )

        dietary_needs = st.text_input(
            "Dietary Needs (optional)",
            value=saved_prefs.get("dietary_needs", "") if saved_prefs else "",
            placeholder="e.g. vegetarian, no peanuts",
        )

        st.markdown("<br>", unsafe_allow_html=True)
        generate_btn = st.button("🚀 Generate Itinerary", use_container_width=True, type="primary")

    with tab_history:
        st.markdown("##### Past Trips")
        history = load_trip_history("default", limit=10)

        if not history:
            st.info("No past trips yet. Generate your first itinerary!")
        else:
            for i, trip in enumerate(history):
                with st.expander(
                    f"🗺️ {trip.get('destination', 'Unknown')} — {trip.get('dates', 'N/A')}",
                    expanded=False,
                ):
                    st.caption(f"💰 ${trip.get('budget', '?')} · {trip.get('travel_style', '?').title()} · {trip.get('created_at', '?')}")
                    if trip.get("weather_summary"):
                        st.caption(f"🌦️ {trip['weather_summary'][:120]}...")
                    if trip.get("itinerary"):
                        st.markdown(trip["itinerary"][:500] + "...")


# ================================
# HERO SECTION
# ================================
st.markdown('<p class="hero-title">🌍 AI Travel Planner</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-subtitle">'
    'A multi-agent AI assistant powered by <strong>5 specialized agents</strong> working together — '
    'live destination research, real-time weather, verified places from OpenStreetMap, '
    'smart budget allocation, and intelligent validation.'
    '</p>',
    unsafe_allow_html=True,
)

# Architecture info
with st.expander("🤖 How the Multi-Agent System Works"):
    st.markdown("""
    <table class="arch-table">
        <tr><th>Agent</th><th>Source</th><th>Role</th></tr>
        <tr><td>🔍 Destination</td><td>Tavily Search</td><td>Researches top attractions & activities</td></tr>
        <tr><td>🌦️ Weather</td><td>Open-Meteo (free)</td><td>Fetches per-day weather forecast</td></tr>
        <tr><td>💰 Budget</td><td>Logic Engine</td><td>Splits budget by category & travel style</td></tr>
        <tr><td>🧠 Planner</td><td>Gemini LLM</td><td>Assembles the final day-by-day itinerary</td></tr>
        <tr><td>✅ Validator</td><td>Gemini + Rules</td><td>Checks quality, retries up to 3× if needed</td></tr>
    </table>
    """, unsafe_allow_html=True)

st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)


# ================================
# GENERATE ITINERARY
# ================================
if generate_btn:
    if not destination or not interests:
        st.warning("⚠️ Please enter a destination and select at least one interest.")
    else:
        preferences = {
            "destination": destination,
            "budget": budget,
            "interests": interests,
            "dates": dates,
            "travel_style": travel_style,
            "dietary_needs": dietary_needs,
        }

        # ---- Agent Pipeline Progress ----
        progress_container = st.empty()
        step_names = [
            ("🔍", "Destination"),
            ("🌦️", "Weather"),
            ("💰", "Budget"),
            ("🧠", "Planner"),
            ("✅", "Validator"),
        ]

        def render_pipeline(active_idx=-1, all_done=False):
            steps_html = '<div style="display:flex; gap:0.5rem; flex-wrap:wrap; margin-bottom:1rem;">'
            for i, (icon, name) in enumerate(step_names):
                if all_done:
                    cls = "done"
                elif i <= active_idx:
                    cls = "active" if i == active_idx else "done"
                else:
                    cls = ""
                status = "✓" if (all_done or i < active_idx) else ("⏳" if i == active_idx else "")
                steps_html += f'<div class="pipeline-step {cls}">{icon} {name} {status}</div>'
            steps_html += '</div>'
            progress_container.markdown(steps_html, unsafe_allow_html=True)

        render_pipeline(active_idx=0)
        progress_bar = st.progress(10, text="⚡ Running multi-agent workflow...")

        try:
            progress_bar.progress(20, text="🔍 Agents researching in parallel...")
            render_pipeline(active_idx=3)

            # Run the full workflow
            result = workflow_app.invoke({
                "preferences": preferences,
                "user_name": user_name if user_name != "Traveler" else "default",
            })

            # All done
            progress_bar.progress(100, text="✅ Itinerary ready!")
            render_pipeline(all_done=True)

            # Extract results
            itinerary = result.get("itinerary", "No itinerary generated.")
            weather_data = result.get("weather_data", {})
            budget_plan = result.get("budget_plan", {})
            # places = result.get("places", {})
            is_valid = result.get("is_valid", True)
            retry_count = result.get("retry_count", 0)
            validation_errors = result.get("validation_errors", [])

            st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)

            # ================================
            # VALIDATION STATUS
            # ================================
            if is_valid:
                retry_text = f" after {retry_count} retry(ies)" if retry_count > 0 else " on first attempt"
                st.markdown(
                    f'<div class="badge success">✅ Itinerary validated{retry_text}</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="badge warning">⚠️ Itinerary has minor issues (max retries reached)</div>',
                    unsafe_allow_html=True,
                )
                with st.expander("View Validation Details"):
                    for error in validation_errors:
                        st.markdown(f"- ❌ {error}")

            st.markdown("<br>", unsafe_allow_html=True)

            # ================================
            # ITINERARY (Main Output)
            # ================================
            st.markdown("""
                <div class="section-header">
                    <div class="section-icon blue">📅</div>
                    <div>
                        <p class="section-title">Your Personalized Itinerary</p>
                        <p class="section-desc">Day-by-day plan crafted by AI from live data</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            # Parse itinerary into day blocks for styled rendering
            st.markdown('<div class="glass-card-accent">', unsafe_allow_html=True)
            st.markdown(itinerary)
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)

            # ================================
            # WEATHER FORECAST
            # ================================
            st.markdown("""
                <div class="section-header">
                    <div class="section-icon orange">🌦️</div>
                    <div>
                        <p class="section-title">Weather Forecast</p>
                        <p class="section-desc">Real data from Open-Meteo — plan for the conditions</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            if isinstance(weather_data, dict) and "daily" in weather_data:
                location_name = weather_data.get("location", destination)
                country = weather_data.get("country", "")
                st.caption(f"📍 {location_name}, {country}")

                daily = weather_data["daily"]
                cols = st.columns(min(len(daily), 7))

                for i, day in enumerate(daily):
                    if i >= 7:
                        break
                    with cols[i]:
                        desc = day.get("weather_description", "?")
                        # Weather emoji mapping
                        if "clear" in desc.lower() or "sunny" in desc.lower():
                            emoji = "☀️"
                        elif "cloud" in desc.lower() or "overcast" in desc.lower():
                            emoji = "☁️"
                        elif "rain" in desc.lower() or "drizzle" in desc.lower():
                            emoji = "🌧️"
                        elif "snow" in desc.lower():
                            emoji = "❄️"
                        elif "thunder" in desc.lower():
                            emoji = "⛈️"
                        elif "fog" in desc.lower():
                            emoji = "🌫️"
                        else:
                            emoji = "🌤️"

                        temp_max = day.get("temp_max", "?")
                        temp_min = day.get("temp_min", "?")
                        precip = day.get("precipitation_mm", 0)

                        card_html = f"""
                        <div class="weather-card">
                            <div class="weather-date">{day.get('date', '?')}</div>
                            <div class="weather-emoji">{emoji}</div>
                            <div class="weather-temp">{temp_max}°C</div>
                            <div class="weather-low">Low: {temp_min}°C</div>
                            <div class="weather-desc">{desc}</div>
                            <div class="weather-precip">💧 {precip}mm</div>
                        </div>
                        """
                        st.markdown(card_html, unsafe_allow_html=True)

                with st.expander("📊 Raw Weather Data"):
                    st.json(weather_data)

            elif isinstance(weather_data, dict) and "error" in weather_data:
                st.warning(f"Weather unavailable: {weather_data['error']}")
            else:
                st.info("No weather data available.")

            st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)

            # ================================
            # BUDGET BREAKDOWN
            # ================================
            st.markdown("""
                <div class="section-header">
                    <div class="section-icon green">💰</div>
                    <div>
                        <p class="section-title">Budget Breakdown</p>
                        <p class="section-desc">Smart allocation by category and travel style</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            if isinstance(budget_plan, dict) and "per_day" in budget_plan:
                # Top-level metrics
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    st.markdown(f"""
                    <div class="budget-metric">
                        <div class="budget-label">Total Budget</div>
                        <div class="budget-value">${budget_plan.get('total_budget', '?')}</div>
                    </div>""", unsafe_allow_html=True)
                with m2:
                    st.markdown(f"""
                    <div class="budget-metric">
                        <div class="budget-label">Per Day</div>
                        <div class="budget-value blue">${budget_plan.get('daily_budget', '?')}</div>
                    </div>""", unsafe_allow_html=True)
                with m3:
                    st.markdown(f"""
                    <div class="budget-metric">
                        <div class="budget-label">Duration</div>
                        <div class="budget-value orange">{budget_plan.get('num_days', '?')} days</div>
                    </div>""", unsafe_allow_html=True)
                with m4:
                    st.markdown(f"""
                    <div class="budget-metric">
                        <div class="budget-label">Style</div>
                        <div class="budget-value purple">{budget_plan.get('travel_style', '?').title()}</div>
                    </div>""", unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)

                # Daily allocation table - FIXED to prevent Markdown code block rendering
                per_day = budget_plan["per_day"]
                num_days = budget_plan.get("num_days", 1)

                table_html = f'<table class="arch-table"><tr><th>Category</th><th>Per Day</th><th>Total ({num_days} days)</th><th>Share</th></tr>'

                daily_total = sum(per_day.values())
                icons = {"hotel": "🏨", "food": "🍽️", "transport": "🚗", "activities": "🎭"}

                for cat, amount in per_day.items():
                    pct = round(amount / daily_total * 100) if daily_total > 0 else 0
                    icon = icons.get(cat, "📌")
                    total = round(amount * num_days, 2)
                    bar_color = {"hotel": "#667eea", "food": "#2ecc71", "transport": "#f39c12", "activities": "#9b59b6"}.get(cat, "#667eea")
                    
                    table_html += f'<tr><td>{icon} {cat.title()}</td><td>${amount}</td><td>${total}</td>'
                    table_html += f'<td><div style="display:flex;align-items:center;gap:0.5rem;">'
                    table_html += f'<div style="background:{bar_color};height:8px;border-radius:4px;width:{pct}%;min-width:4px;"></div>'
                    table_html += f'<span>{pct}%</span></div></td></tr>'

                table_html += "</table>"
                st.markdown(table_html, unsafe_allow_html=True)

            st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)

            

            # ================================
            # EXPORT
            # ================================
            st.markdown("""
                <div class="section-header">
                    <div class="section-icon red">📥</div>
                    <div>
                        <p class="section-title">Export Itinerary</p>
                        <p class="section-desc">Take your plan offline</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            exp_col1, exp_col2, _ = st.columns([1, 1, 2])

            with exp_col1:
                txt_content = export_as_text(itinerary, destination, dates)
                st.download_button(
                    label="📄 Download .TXT",
                    data=txt_content,
                    file_name=f"itinerary_{destination.lower().replace(' ', '_')}.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

            

        except Exception as e:
            logger.exception("Trip planning failed")
            progress_bar.progress(100, text="❌ Error occurred")
            st.error("❌ Something went wrong while planning your trip.")
            st.code(str(e))

# ================================
# FOOTER
# ================================
st.markdown('<hr class="styled-divider">', unsafe_allow_html=True)
st.markdown(
    '<p style="text-align:center; color:#5a5a80; font-size:0.8rem;">'
    'Built with ❤️ using Gemini Flash Lite · Tavily · Open-Meteo · OpenStreetMap · LangGraph'
    '</p>',
    unsafe_allow_html=True,
)