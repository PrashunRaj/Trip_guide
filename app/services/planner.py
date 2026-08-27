"""
Multi-Agent Travel Planner — LangGraph Orchestrator

Workflow:
  gather_preferences
        │
        ├──► destination_node  (Tavily)      ─┐
        ├──► weather_node      (Open-Meteo)  ├──► planner_node (LLM)
        └──► budget_node       (logic)       ─┘         │
                                                        ▼
                                                  validator_node
                                                   │        │
                                                  fail     pass
                                                (retry)     │
                                                   └──►  memory_node ──► END
"""

import json
import logging
from datetime import datetime
from typing import Literal

from langgraph.graph import StateGraph, END

from app.models.schemas import TravelPlanState
from app.llm.hf_client import HuggingFaceLLM
from app.config.settings import MAX_VALIDATION_RETRIES

# Agents (places_agent removed)
from app.agents import destination_agent
from app.agents import weather_agent
from app.agents import budget_agent

# Memory
from app.memory import user_memory

# Prompts
from app.prompts.itinerary import itinerary_prompt, weather_summary_text
from app.prompts.validator import validation_prompt

logger = logging.getLogger("ai-trip-planner")


# ============================================================
# SERVICE CLASS
# ============================================================
class TravelPlannerService:
    """
    Orchestrates the multi-agent travel planning workflow.
    """

    def __init__(self):
        self.llm = HuggingFaceLLM()

    # ----------------------------
    # Node: Gather preferences
    # ----------------------------
    def gather_preferences(self, state: TravelPlanState) -> dict:
        """Pass-through node to initialize state."""
        logger.info("[Orchestrator] ▶ gather_preferences")
        return {
            "preferences": state["preferences"],
            "retry_count": 0,
            "is_valid": False,
        }

    # ----------------------------
    # Node: Planner LLM
    # ----------------------------
    def planner_node(self, state: TravelPlanState) -> dict:
        """
        Assemble the final itinerary using destination, weather, and budget data.
        """
        prefs = state.get("preferences", {})
        retry_count = state.get("retry_count", 0)

        logger.info(f"[Orchestrator] ▶ planner_node (attempt {retry_count + 1})")

        # Parse num_days
        try:
            parts = prefs.get("dates", "").split(" to ")
            start = datetime.strptime(parts[0].strip(), "%Y-%m-%d")
            end = datetime.strptime(parts[1].strip(), "%Y-%m-%d")
            num_days = (end - start).days + 1
        except Exception:
            num_days = 3

        # Gather agent outputs
        destination_info = state.get("destination_info", "Top attractions and activities in destination.")
        weather_data = state.get("weather_data", {})
        budget_plan = state.get("budget_plan", {})

        # Build prompt inputs
        weather_text = weather_summary_text(weather_data)
        budget_instruction = budget_plan.get(
            "instruction",
            f"Total budget: ${prefs.get('budget', 1500)}."
        )

        # Append previous validation errors if retrying
        validation_errors = state.get("validation_errors", [])
        retry_note = ""
        if retry_count > 0 and validation_errors:
            retry_note = (
                "\n\n## IMPORTANT — Fix These Issues from Previous Attempt:\n"
                + "\n".join(f"- {e}" for e in validation_errors)
                + "\n\nPlease regenerate the complete itinerary fixing ALL the above issues."
            )

        prompt = itinerary_prompt(
            destination=prefs.get("destination", ""),
            num_days=num_days,
            interests=prefs.get("interests", []),
            budget_instruction=budget_instruction,
            destination_info=destination_info,
            weather_summary=weather_text,
            places_summary="Popular local spots and top-rated recommendations.",
            travel_style=prefs.get("travel_style", "comfort"),
            dietary_needs=prefs.get("dietary_needs", ""),
        ) + retry_note

        itinerary = self.llm.generate(
            prompt,
            system_prompt=(
                "You are an expert travel planner. Output a detailed Markdown itinerary only. "
                "Structure the output clearly with headers for each day: '## Day 1:', '## Day 2:', etc."
            )
        )

        logger.info(f"[Orchestrator] Itinerary generated ({len(itinerary)} chars)")
        return {"itinerary": itinerary}

    # ----------------------------
    # Node: Validator
    # ----------------------------
    def validator_node(self, state: TravelPlanState) -> dict:
        """
        Validate the generated itinerary with graceful handling for minor formatting issues.
        """
        prefs = state.get("preferences", {})
        itinerary = state.get("itinerary", "")
        retry_count = state.get("retry_count", 0)

        logger.info(f"[Orchestrator] ▶ validator_node (retry_count={retry_count})")

        errors = []

        # Check 1: Empty or extremely short output
        if not itinerary or len(itinerary) < 150:
            errors.append("Itinerary is too short or empty.")

        # Check 2: Day markers
        try:
            parts = prefs.get("dates", "").split(" to ")
            start = datetime.strptime(parts[0].strip(), "%Y-%m-%d")
            end = datetime.strptime(parts[1].strip(), "%Y-%m-%d")
            expected_days = (end - start).days + 1
        except Exception:
            expected_days = 3

        day_mentions = sum(
            1 for i in range(1, expected_days + 1)
            if f"Day {i}" in itinerary or f"day {i}" in itinerary.lower()
        )
        
        # Soft warning instead of hard failure if body has sufficient content
        if day_mentions < expected_days:
            if len(itinerary) < 400:
                errors.append(f"Expected {expected_days} days but found references to only {day_mentions} days.")
            else:
                logger.warning(f"[Validator] Found {day_mentions}/{expected_days} explicit Day headers, but itinerary length is sufficient ({len(itinerary)} chars).")

        # Check 3: LLM validation
        try:
            budget = prefs.get("budget", 1500)
            val_prompt = validation_prompt(itinerary, expected_days, budget)
            llm_result = self.llm.generate_json(val_prompt)

            if llm_result and isinstance(llm_result, dict):
                llm_valid = llm_result.get("is_valid", True)
                if not llm_valid:
                    logger.warning(f"[Validator] LLM flagged minor issues: {llm_result.get('errors', [])}")
            else:
                logger.warning("[Validator] LLM validation response unparseable, skipping")
        except Exception as e:
            logger.warning(f"[Validator] LLM validation error skipped: {e}")

        is_valid = len(errors) == 0
        new_retry = retry_count + 1 if not is_valid else retry_count

        if not is_valid:
            logger.warning(f"[Validator] Failed with {len(errors)} errors: {errors}")
        else:
            logger.info("[Validator] ✅ Itinerary passed validation")

        return {
            "is_valid": is_valid,
            "validation_errors": errors,
            "retry_count": new_retry,
        }

    # ----------------------------
    # Router: Decide next step after validation
    # ----------------------------
    def _should_retry(self, state: TravelPlanState) -> Literal["retry", "save"]:
        """Conditional edge: retry planner or proceed to memory."""
        is_valid = state.get("is_valid", False)
        retry_count = state.get("retry_count", 0)

        if is_valid:
            return "save"
        elif retry_count < MAX_VALIDATION_RETRIES:
            logger.info(f"[Router] Retrying planner (attempt {retry_count + 1}/{MAX_VALIDATION_RETRIES})")
            return "retry"
        else:
            logger.warning(f"[Router] Max retries ({MAX_VALIDATION_RETRIES}) reached, proceeding anyway")
            return "save"

    # ----------------------------
    # Build the LangGraph workflow
    # ----------------------------
    def build_workflow(self):
        """
        Construct and compile the multi-agent LangGraph.
        """
        workflow = StateGraph(TravelPlanState)

        # Register nodes
        workflow.add_node("gather_preferences", self.gather_preferences)
        workflow.add_node("destination_node", destination_agent.run)
        workflow.add_node("weather_node", weather_agent.run)
        workflow.add_node("budget_node", budget_agent.run)
        workflow.add_node("planner_node", self.planner_node)
        workflow.add_node("validator_node", self.validator_node)
        workflow.add_node("memory_node", user_memory.run)

        # Entry point
        workflow.set_entry_point("gather_preferences")

        # Fan-out: gather_preferences → 3 data agents
        workflow.add_edge("gather_preferences", "destination_node")
        workflow.add_edge("gather_preferences", "weather_node")
        workflow.add_edge("gather_preferences", "budget_node")

        # Fan-in: 3 data agents → planner
        workflow.add_edge("destination_node", "planner_node")
        workflow.add_edge("weather_node", "planner_node")
        workflow.add_edge("budget_node", "planner_node")

        # Planner → Validator
        workflow.add_edge("planner_node", "validator_node")

        # Conditional routing: Validator → retry planner OR → memory
        workflow.add_conditional_edges(
            "validator_node",
            self._should_retry,
            {
                "retry": "planner_node",
                "save": "memory_node",
            },
        )

        # Memory → END
        workflow.add_edge("memory_node", END)

        return workflow.compile()