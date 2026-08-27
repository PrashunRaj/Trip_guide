"""
Destination Agent — Uses Tavily to research destination information.

Searches for top attractions, activities, restaurants, and local tips
matching the user's interests. Returns curated text snippets.
"""

import logging
import time
from tavily import TavilyClient

from app.config.settings import TAVILY_API_KEY, TAVILY_MAX_RESULTS, DESTINATION_INFO_MAX_CHARS
from app.models.schemas import TravelPlanState

logger = logging.getLogger("ai-trip-planner")

# Module-level Tavily client (reused across calls)
_tavily = TavilyClient(api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None

MAX_RETRIES = 2


def run(state: TravelPlanState) -> dict:
    """
    LangGraph node function: Fetch destination info via Tavily search.

    Reads: state["preferences"]["destination"], state["preferences"]["interests"]
    Returns: {"destination_info": str}
    """
    prefs = state.get("preferences", {})
    destination = prefs.get("destination", "")
    interests = prefs.get("interests", [])

    if not destination:
        return {"destination_info": "Destination not specified."}

    if not _tavily:
        return {"destination_info": "Tavily API key not configured."}

    interests_str = ", ".join(interests) if interests else "travel"
    query = f"Top attractions and activities in {destination} for {interests_str} travelers"

    # Retry loop with exponential backoff
    for attempt in range(MAX_RETRIES + 1):
        try:
            logger.info(f"[Destination Agent] Searching: '{query}' (attempt {attempt + 1})")

            info = _tavily.search(
                query=query,
                max_results=TAVILY_MAX_RESULTS,
                search_depth="advanced",
            )

            results = info.get("results", [])
            if not results:
                return {"destination_info": f"No information found for {destination}."}

            # Extract and combine content snippets
            snippets = [
                r.get("content", "").strip()
                for r in results
                if r.get("content")
            ]
            combined = " ".join(snippets)

            # Trim to max chars at a word boundary
            if len(combined) > DESTINATION_INFO_MAX_CHARS:
                combined = combined[:DESTINATION_INFO_MAX_CHARS]
                last_space = combined.rfind(" ")
                if last_space != -1:
                    combined = combined[:last_space] + "…"

            logger.info(f"[Destination Agent] Got {len(snippets)} snippets ({len(combined)} chars)")
            return {"destination_info": combined}

        except Exception as e:
            logger.warning(f"[Destination Agent] Attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s
            else:
                return {"destination_info": f"Destination search failed: {str(e)}"}

    return {"destination_info": "Destination search failed after retries."}
