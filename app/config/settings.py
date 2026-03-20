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
# GEMINI CONFIG (High Throughput)
# ================================
# This model has the highest free-tier rate limits (30 RPM / 1500 RPD)
GEMINI_MODEL_NAME = "models/gemini-2.5-flash-lite"

GEMINI_TEMPERATURE = 0.7
GEMINI_MAX_TOKENS = 700 

# Initialize the model
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(model_name=GEMINI_MODEL_NAME)

def generate_safe_content(prompt):
    """Generates content with automatic retry if limits are hit."""
    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": GEMINI_TEMPERATURE,
                "max_output_tokens": GEMINI_MAX_TOKENS,
            },
            # Built-in retry mechanism to handle '429 Resource Exhausted'
            request_options={"retry": retry.Retry(initial=2.0, multiplier=2.0, maximum=60.0)}
        )
        return response.text
    except Exception as e:
        return f"Error: {e}"

# Example Usage:
# print(generate_safe_content("Plan a 3-day trip to Paris."))