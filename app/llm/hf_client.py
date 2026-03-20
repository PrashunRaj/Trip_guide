import google.generativeai as genai
from app.config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL_NAME,
    GEMINI_TEMPERATURE,
    GEMINI_MAX_TOKENS,
)

class HuggingFaceLLM:
    """
    Gemini LLM client (kept name for compatibility).
    Stable, no cold starts, production-grade.
    """

    def __init__(self):
        genai.configure(api_key=GEMINI_API_KEY)

        self.model = genai.GenerativeModel(
            model_name=GEMINI_MODEL_NAME,
            generation_config={
                "temperature": GEMINI_TEMPERATURE,
                "max_output_tokens": GEMINI_MAX_TOKENS,
            }
        )

    def generate(self, prompt: str) -> str:
        system_prompt = (
            "You are a helpful travel planning assistant.\n"
            "Return the itinerary in Markdown format with day-wise breakdown.\n"
        )

        try:
            response = self.model.generate_content(
                f"{system_prompt}\n{prompt}"
            )

            return response.text.strip()

        except Exception as e:
            return f"❌ LLM Error: {str(e)}"
