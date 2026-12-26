
import json

from sage.llm.ollama_client import OllamaClient

#decide what to do:
 
class Planner:
    def __init__(self, llm: OllamaClient):
        self.llm = llm

    def create_plan(self, objective: str) -> list[dict]:
        prompt = f"""
You are the planning component of SAGE, an autonomous
software engineering agent.

Convert the following objective into clear, actionable steps.

Objective: {objective}

Return ONLY valid JSON in this format:

{{
    "steps": [
        {{
            "step_id": 1,
            "description": "Scan project files"
        }}
    ]
}}

Rules:
- Steps must be sequential.
- Each step must describe one action.
- Do not execute anything.
- Return JSON only.
"""

        response = self.llm.generate(prompt)
        

        try:
            data = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Planner returned invalid JSON."
            ) from error

        steps = data.get("steps")

        if not isinstance(steps, list) or not steps:
            raise ValueError("Planner returned no valid steps.")

        return steps
