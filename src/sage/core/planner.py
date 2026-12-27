
import json

from sage.llm.ollama_client import OllamaClient


class Planner:

    def __init__(self, llm: OllamaClient):
        self.llm = llm

    def create_plan(
        self,
        objective: str,
        available_tools: list[dict]
    ) -> list[dict]:

        prompt = f"""
You are the planning component of SAGE.

Objective: {objective}

Available tools:
{json.dumps(available_tools, indent=2)}

Create sequential steps to achieve the objective.

Return ONLY valid JSON in this format:

{{
    "steps": [
        {{
            "step_id": 1,
            "description": "List project files",
            "tool": "list_files",
            "arguments": {{
                "relative_path": "."
            }}
        }}
    ]
}}

Rules:
- Use only tools from the available tools list.
- Every step must specify a tool and arguments.
- Do not invent tool names.
- Arguments must match the tool's expected function parameters.
- Return JSON only.
"""

        response = self.llm.generate(prompt)

        print("\nRAW PLANNER RESPONSE:")
        print(repr(response))

        # Remove Markdown code fences if present
        response = response.strip()

        if response.startswith("```"):
            response = response.split("\n", 1)[1]

        if response.endswith("```"):
            response = response[:-3].strip()

        # Parse JSON response
        try:
            data = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                "Planner returned invalid JSON."
            ) from error

        # Validate plan
        steps = data.get("steps")

        if not isinstance(steps, list) or not steps:
            raise ValueError("Planner returned no valid steps.")

        return steps
