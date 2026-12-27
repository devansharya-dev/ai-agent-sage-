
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

Objective:
{objective}

Available tools and their exact parameters:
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
        }},
        {{
            "step_id": 2,
            "description": "Read README file",
            "tool": "read_file",
            "arguments": {{
                "relative_path": "README.md"
            }}
        }}
    ]
}}

Rules:
- Use only registered tools.
- Use exact tool names.
- Use exact parameter names shown in the tool definitions.
- Never invent parameter names.
- Include all required parameters.
- Do not include unsupported parameters.
- Every step must have step_id, description, tool and arguments.
- Return JSON only.
"""

        response = self.llm.generate(prompt)

        print("\nRAW PLANNER RESPONSE:")
        print(repr(response))

        response = response.strip()

        # Remove Markdown code fences
        if response.startswith("```"):
            response = response.split("\n", 1)[1]

        if response.endswith("```"):
            response = response[:-3].strip()

        # Parse JSON
        try:
            data = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Planner returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Planner response must be a JSON object.")

        steps = data.get("steps")

        if not isinstance(steps, list) or not steps:
            raise ValueError("Planner returned no valid steps.")

        # Validate every planned step
        tool_map = {
            tool["name"]: tool
            for tool in available_tools
        }

        for step in steps:

            if not isinstance(step, dict):
                raise ValueError("Invalid step format.")

            required_fields = {
                "step_id",
                "description",
                "tool",
                "arguments"
            }

            if not required_fields.issubset(step):
                raise ValueError("Planner returned an incomplete step.")

            tool_name = step["tool"]
            arguments = step["arguments"]

            if tool_name not in tool_map:
                raise ValueError(f"Unknown tool selected: {tool_name}")

            if not isinstance(arguments, dict):
                raise ValueError(
                    f"Invalid arguments for tool: {tool_name}"
                )

            allowed_parameters = {
                parameter["name"]
                for parameter in tool_map[tool_name]["parameters"]
            }

            invalid_parameters = (
                set(arguments.keys()) - allowed_parameters
            )

            if invalid_parameters:
                raise ValueError(
                    f"Invalid parameters for '{tool_name}': "
                    f"{invalid_parameters}. "
                    f"Allowed parameters: {allowed_parameters}"
                )

        return steps
