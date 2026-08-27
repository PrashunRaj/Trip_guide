import json
import google.generativeai as genai
from google.api_core import retry as api_retry
from app.config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL_NAME,
    GEMINI_TEMPERATURE,
    GEMINI_MAX_TOKENS,
)


class HuggingFaceLLM:
    """
    Gemini LLM client (class name kept for backward compatibility).
    Uses Google Gemini Flash Lite — free tier, fast, production-grade.
    """

    def __init__(
        self,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(
            model_name=GEMINI_MODEL_NAME,
            generation_config={
                "temperature": temperature or GEMINI_TEMPERATURE,
                "max_output_tokens": max_tokens or GEMINI_MAX_TOKENS,
            },
        )

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate text from a prompt with optional system instruction."""
        default_system = (
            "You are a helpful travel planning assistant.\n"
            "Return the itinerary in Markdown format with day-wise breakdown.\n"
        )
        full_prompt = f"{system_prompt or default_system}\n{prompt}"

        try:
            response = self.model.generate_content(
                full_prompt,
                request_options={
                    "retry": api_retry.Retry(
                        initial=2.0, multiplier=2.0, maximum=60.0
                    )
                },
            )
            return response.text.strip()
        except Exception as e:
            return f"❌ LLM Error: {str(e)}"

    def generate_json(self, prompt: str) -> dict | None:
        """Generate content and attempt to parse as JSON."""
        try:
            raw = self.generate(prompt, system_prompt="Return ONLY valid JSON. No markdown, no explanation.")
            # Strip markdown code fences if present
            clean = raw.replace("```json", "").replace("```", "").strip()
            return json.loads(clean)
        except (json.JSONDecodeError, Exception):
            return None
