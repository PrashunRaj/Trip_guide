import os
from dotenv import load_dotenv
import google.generativeai as genai
from google.api_core import retry

load_dotenv()

# ================================
# API KEYS
# ================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY not found in .env")

# ================================
# GEMINI CONFIG
# ================================
GEMINI_MODEL_NAME = "models/gemini-3.5-flash-lite"
GEMINI_TEMPERATURE = 0.7
GEMINI_MAX_TOKENS = 1500

# Initialize the global Gemini model
genai.configure(api_key=GEMINI_API_KEY)

# ================================
# FREE API ENDPOINTS (no keys needed)
# ================================
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_API_URL = "https://overpass-api.de/api/interpreter"

# ================================
# WORKFLOW SETTINGS
# ================================
MAX_VALIDATION_RETRIES = 3
TAVILY_MAX_RESULTS = 3
DESTINATION_INFO_MAX_CHARS = 800
OVERPASS_SEARCH_RADIUS_METERS = 5000
OVERPASS_MAX_RESULTS_PER_CATEGORY = 5

# ================================
# BUDGET DEFAULTS
# ================================
BUDGET_SPLIT = {
    "hotel": 0.40,
    "food": 0.30,
    "transport": 0.20,
    "activities": 0.10,
}

# ================================
# SQLITE
# ================================
SQLITE_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "travel_planner.db")


def get_gemini_model(temperature: float | None = None, max_tokens: int | None = None):
    """Factory to create a Gemini GenerativeModel with optional overrides."""
    return genai.GenerativeModel(
        model_name=GEMINI_MODEL_NAME,
        generation_config={
            "temperature": temperature or GEMINI_TEMPERATURE,
            "max_output_tokens": max_tokens or GEMINI_MAX_TOKENS,
        },
    )


def generate_safe_content(prompt: str) -> str:
    """Generates content with automatic retry if rate-limits are hit."""
    model = get_gemini_model()
    try:
        response = model.generate_content(
            prompt,
            request_options={
                "retry": retry.Retry(initial=2.0, multiplier=2.0, maximum=60.0)
            },
        )
        return response.text
    except Exception as e:
        return f"Error: {e}"