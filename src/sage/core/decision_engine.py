
import json

from sage.llm.ollama_client import OllamaClient


class DecisionEngine:

    def __init__(self, llm: OllamaClient):
        self.llm = llm

    def decide(self, state, available_tools: list[dict]) -> dict:

        blocked_actions = state.context.get("blocked_actions", [])

        prompt = f"""
You are the decision-making engine of SAGE.

OBJECTIVE:
{state.objective}

AVAILABLE TOOLS:
{json.dumps(available_tools, indent=2)}

PREVIOUS DECISIONS:
{json.dumps(state.decisions, indent=2)}

PREVIOUS TOOL RESULTS:
{json.dumps(state.tool_results, indent=2)}

BLOCKED ACTIONS:
{json.dumps(blocked_actions, indent=2)}

COMPLETED STEPS:
{json.dumps(state.completed_steps, indent=2)}

CURRENT ITERATION:
{state.iteration_count}

Choose exactly one action.

USE_TOOL format:
{{
    "action": "USE_TOOL",
    "tool": "list_files",
    "arguments": {{
        "relative_path": "."
    }},
    "description": "List project files",
    "reason": "I need to inspect the project."
}}

FINISH format:
{{
    "action": "FINISH",
    "result": "The README file is empty.",
    "reason": "The requested file was read and returned no content."
}}

RULES:
- Use only registered tools.
- Use exact parameter names.
- Execute only one tool per decision.
- Never repeat an action listed in BLOCKED ACTIONS.
- Review previous tool results before choosing an action.
- Do not repeat successful tool calls unnecessarily.
- An empty file is valid evidence. Do not invent its contents.
- FINISH only when the objective is satisfied.
- The final result must describe actual findings.
- Return valid JSON only.
"""

        response = self.llm.generate(prompt)

        print("\nRAW DECISION RESPONSE:")
        print(repr(response))

        response = response.strip()

        if response.startswith("```"):
            response = response.split("\n", 1)[1]

        if response.endswith("```"):
            response = response[:-3].strip()

        try:
            decision = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                "Decision Engine returned invalid JSON."
            ) from error

        if not isinstance(decision, dict):
            raise ValueError("Decision must be a JSON object.")

        action = decision.get("action")

        if action not in ("USE_TOOL", "FINISH"):
            raise ValueError(f"Invalid action: {action}")

        if action == "USE_TOOL":

            tool_name = decision.get("tool")
            arguments = decision.get("arguments")

            registered_names = {
                tool["name"] for tool in available_tools
            }

            if tool_name not in registered_names:
                raise ValueError(
                    f"Unknown tool: {tool_name}"
                )

            if not isinstance(arguments, dict):
                raise ValueError(
                    "Tool arguments must be a dictionary."
                )

            decision.setdefault("description", tool_name)

        if action == "FINISH":

            if not isinstance(decision.get("result"), str):
                raise ValueError(
                    "FINISH must include a result."
                )

        return decision
