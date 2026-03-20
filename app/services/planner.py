# from datetime import datetime
# from typing import TypedDict

# import json
# from langgraph.graph import StateGraph, END
# from tavily import TavilyClient

# from app.llm.hf_client import HuggingFaceLLM
# from app.config.settings import TAVILY_API_KEY


# # ================================
# # STATE DEFINITION
# # ================================
# class TravelPlanState(TypedDict):
#     preferences: dict
#     destination_info: str
#     itinerary: str
#     weather: str


# # ================================
# # SERVICE CLASS
# # ================================
# class TravelPlannerService:
#     """
#     Orchestrates the end-to-end travel planning workflow.

#     Uses:
#     - Tavily → live web search (facts, weather)
#     - Hugging Face LLM → reasoning & itinerary generation
#     """

#     def __init__(self):
#         self.llm = HuggingFaceLLM()
#         self.tavily = TavilyClient(api_key=TAVILY_API_KEY)

#     # ----------------------------
#     # Step 1: Gather preferences
#     # ----------------------------
#     def gather_preferences(self, state: TravelPlanState):
#         return {"preferences": state["preferences"]}

#     # ----------------------------
#     # Step 2: Fetch destination info (Tavily)
#     # ----------------------------
#     def fetch_destination_info(self, state: TravelPlanState):
#         prefs = state["preferences"]
#         destination = prefs.get("destination", "")
#         interests = prefs.get("interests", [])

#         if not destination:
#             return {"destination_info": "Destination not specified."}

#         query = f"Top attractions and activities in {destination} for {', '.join(interests)}"

#         info = self.tavily.search(
#             query=query,
#             max_results=3,
#             search_depth="advanced"
#         )

#         results = info.get("results", [])
#         if not results:
#             return {"destination_info": f"No information found for {destination}."}

#         snippets = [
#             result.get("content", "").strip()
#             for result in results
#             if result.get("content")
#         ]

#         combined_info = " ".join(snippets)

#         if len(combined_info) > 500:
#             combined_info = combined_info[:500]
#             last_space = combined_info.rfind(" ")
#             if last_space != -1:
#                 combined_info = combined_info[:last_space] + "…"

#         return {"destination_info": combined_info}

#     # ----------------------------
#     # Step 3: Generate itinerary (Hugging Face LLM)
#     # ----------------------------
#     def generate_itinerary(self, state: TravelPlanState):
#         prefs = state["preferences"]
#         dates = prefs.get("dates", "")

#         try:
#             start_date, end_date = dates.split(" to ")
#             start = datetime.strptime(start_date, "%Y-%m-%d")
#             end = datetime.strptime(end_date, "%Y-%m-%d")
#             num_days = (end - start).days + 1
#         except Exception:
#             num_days = 5  # fallback

#         prompt = (
#             f"Generate a detailed {num_days}-day travel itinerary for {prefs.get('destination')}.\n"
#             f"Total budget: ${prefs.get('budget')}.\n"
#             f"Traveler interests: {', '.join(prefs.get('interests', []))}.\n"
#             f"Reference information: {state['destination_info']}.\n\n"
#             f"Format:\n"
#             f"- Day X: Morning activity (cost), Afternoon activity (cost), Evening activity (cost)\n"
#             f"- End each day with total daily cost\n"
#             f"- Ensure total trip cost stays within budget\n"
#             f"- Output only the itinerary, no explanations"
#         )

#         itinerary = self.llm.generate(prompt)
#         return {"itinerary": itinerary}

#     # ----------------------------
#     # Step 4: Fetch weather (Tavily)
#     # ----------------------------
     

#     def check_weather(self, state: TravelPlanState):
#         prefs = state["preferences"]
#         destination = prefs.get("destination", "")
#         dates = prefs.get("dates", "")

#         if not destination or not dates:
#             return {"weather": "Destination or dates not specified."}

#         query = f"Weather forecast for {destination} on {dates}"

#         weather_info = self.tavily.search(
#             query=query,
#             max_results=2,
#             search_depth="basic"
#         )

#         results = weather_info.get("results", [])
#         raw_text = " ".join([r.get("content", "") for r in results])

#         # NEW: Ask Gemini to clean the messy text
#         prompt = f"""
#         The following is raw weather data for {destination}. 
#         Convert it into a clean JSON object with these keys: 
#         'location' (name, country), 'temp_c', 'condition', 'humidity', 'wind_kph'.
        
#         RAW DATA: {raw_text}
        
#         Return ONLY the JSON.
#         """
        
#         # Use the model you configured earlier
#         ai_response = self.model.generate_content(prompt)
        
#         try:
#             # Clean the string and parse it as a dictionary
#             clean_json = json.loads(ai_response.text.strip('`json\n '))
#             return {"weather": clean_json}
#         except:
#             return {"weather": "Formatting failed"}


#     # ----------------------------
#     # Build LangGraph workflow
#     # ----------------------------
#     def build_workflow(self):
#         workflow = StateGraph(TravelPlanState)

#         workflow.add_node("gather_preferences", self.gather_preferences)
#         workflow.add_node("fetch_info", self.fetch_destination_info)
#         workflow.add_node("generate_itinerary", self.generate_itinerary)
#         workflow.add_node("check_weather", self.check_weather)

#         workflow.add_edge("gather_preferences", "fetch_info")
#         workflow.add_edge("fetch_info", "generate_itinerary")
#         workflow.add_edge("generate_itinerary", "check_weather")

#         workflow.set_entry_point("gather_preferences")
#         workflow.add_edge("check_weather", END)

#         return workflow.compile()

import os
import json
from datetime import datetime
from typing import TypedDict

import google.generativeai as genai  # ADDED
from langgraph.graph import StateGraph, END
from tavily import TavilyClient

from app.llm.hf_client import HuggingFaceLLM
from app.config.settings import TAVILY_API_KEY, GEMINI_API_KEY # Ensure GEMINI_API_KEY is imported

# ================================
# STATE DEFINITION
# ================================
class TravelPlanState(TypedDict):
    preferences: dict
    destination_info: str
    itinerary: str
    weather: dict # Changed to dict to support the nice format

# ================================
# SERVICE CLASS
# ================================
class TravelPlannerService:
    def __init__(self):
        # Existing initializations
        self.llm = HuggingFaceLLM()
        self.tavily = TavilyClient(api_key=TAVILY_API_KEY)
        
        # NEW: Initialize Gemini Model
        genai.configure(api_key=GEMINI_API_KEY)
        # Using the "lite" model for speed and high limits as discussed
        self.model = genai.GenerativeModel("models/gemini-2.5-flash-lite")

    def gather_preferences(self, state: TravelPlanState):
        return {"preferences": state["preferences"]}

    def fetch_destination_info(self, state: TravelPlanState):
        prefs = state["preferences"]
        destination = prefs.get("destination", "")
        interests = prefs.get("interests", [])

        if not destination:
            return {"destination_info": "Destination not specified."}

        query = f"Top attractions and activities in {destination} for {', '.join(interests)}"

        info = self.tavily.search(
            query=query,
            max_results=3,
            search_depth="advanced"
        )

        results = info.get("results", [])
        if not results:
            return {"destination_info": f"No information found for {destination}."}

        snippets = [
            result.get("content", "").strip()
            for result in results
            if result.get("content")
        ]

        combined_info = " ".join(snippets)

        if len(combined_info) > 500:
            combined_info = combined_info[:500]
            last_space = combined_info.rfind(" ")
            if last_space != -1:
                combined_info = combined_info[:last_space] + "…"

        return {"destination_info": combined_info}

    def generate_itinerary(self, state: TravelPlanState):
        prefs = state["preferences"]
        dates = prefs.get("dates", "")

        try:
            start_date, end_date = dates.split(" to ")
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            num_days = (end - start).days + 1
        except Exception:
            num_days = 5  

        prompt = (
            f"Generate a detailed {num_days}-day travel itinerary for {prefs.get('destination')}.\n"
            f"Total budget: ${prefs.get('budget')}.\n"
            f"Traveler interests: {', '.join(prefs.get('interests', []))}.\n"
            f"Reference information: {state['destination_info']}.\n\n"
            f"Format:\n"
            f"- Day X: Morning activity (cost), Afternoon activity (cost), Evening activity (cost)\n"
            f"- End each day with total daily cost\n"
            f"- Ensure total trip cost stays within budget\n"
            f"- Output only the itinerary, no explanations"
        )

        itinerary = self.llm.generate(prompt)
        return {"itinerary": itinerary}

    def check_weather(self, state: TravelPlanState):
        prefs = state["preferences"]
        destination = prefs.get("destination", "")
        dates = prefs.get("dates", "")

        if not destination or not dates:
            return {"weather": {"error": "Destination or dates not specified."}}

        query = f"Weather forecast for {destination} on {dates}"

        weather_info = self.tavily.search(
            query=query,
            max_results=2,
            search_depth="basic"
        )

        results = weather_info.get("results", [])
        raw_text = " ".join([r.get("content", "") for r in results])

        # Gemini Prompt for JSON extraction
        prompt = f"""
        Extract the current or forecast weather for {destination} from the text below.
        Return ONLY a JSON object with these exact keys: 
        'location': {{'name': '...', 'country': '...'}}, 
        'temp_c': 00.0, 
        'condition': '...', 
        'humidity': 00, 
        'wind_kph': 00.0
        
        TEXT: {raw_text}
        """
        
        try:
            # self.model is now available because of the __init__ update
            ai_response = self.model.generate_content(prompt)
            # Remove markdown code blocks if present
            clean_text = ai_response.text.replace("```json", "").replace("```", "").strip()
            weather_data = json.loads(clean_text)
            return {"weather": weather_data}
        except Exception as e:
            # Fallback if JSON parsing fails
            return {"weather": {"error": "Could not format weather data."}}

    def build_workflow(self):
        workflow = StateGraph(TravelPlanState)
        workflow.add_node("gather_preferences", self.gather_preferences)
        workflow.add_node("fetch_info", self.fetch_destination_info)
        workflow.add_node("generate_itinerary", self.generate_itinerary)
        workflow.add_node("check_weather", self.check_weather)

        workflow.add_edge("gather_preferences", "fetch_info")
        workflow.add_edge("fetch_info", "generate_itinerary")
        workflow.add_edge("generate_itinerary", "check_weather")
        workflow.set_entry_point("gather_preferences")
        workflow.add_edge("check_weather", END)

        return workflow.compile()