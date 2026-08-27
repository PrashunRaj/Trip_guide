"""
Validator prompt templates.

The validator uses a mix of rule-based checks and LLM-assisted validation
to verify itinerary quality before presenting to the user.
"""


def validation_prompt(itinerary: str, num_days: int, total_budget: int) -> str:
    """
    Prompt for LLM-assisted itinerary validation.

    Asks Gemini to check the itinerary for logical issues.
    """
    return f"""You are a travel itinerary validator. Review the following itinerary and check for issues.

## Itinerary to Validate
{itinerary}

## Validation Criteria
1. Does the itinerary cover exactly {num_days} days? (Each day must have morning, afternoon, evening)
2. Does every activity have an estimated cost?
3. Is the total estimated cost within the ${total_budget} budget?
4. Are there any time conflicts (overlapping activities)?
5. Is the itinerary logically coherent (reasonable travel times between locations)?

## Response Format
Return ONLY a JSON object:
{{
    "is_valid": true/false,
    "errors": ["list of specific issues found"],
    "suggestions": ["list of improvement suggestions"]
}}

If the itinerary is good, return:
{{
    "is_valid": true,
    "errors": [],
    "suggestions": []
}}

Return ONLY the JSON, no markdown fences, no explanation.
"""
