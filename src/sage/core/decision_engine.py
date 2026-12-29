
import json

from sage.llm.ollama_client import OllamaClient


class DecisionEngine:

    def __init__(self, llm: OllamaClient):
        self.llm = llm

    def decide(self, state, available_tools: list[dict]) -> dict:

        blocked_actions = state.context.get(
            "blocked_actions",
            [],
        )

        decision_feedback = state.context.get(
            "decision_feedback"
        )

        prompt = f"""
You are the decision-making engine of SAGE.

Your responsibility is to complete the user's objective
using the available tools.

OBJECTIVE:
{state.objective}

AVAILABLE TOOLS:
{json.dumps(available_tools, indent=2, default=str)}

PREVIOUS DECISIONS:
{json.dumps(state.decisions, indent=2, default=str)}

PREVIOUS TOOL RESULTS:
{json.dumps(state.tool_results, indent=2, default=str)}

BLOCKED ACTIONS:
{json.dumps(blocked_actions, indent=2, default=str)}

LATEST DECISION FEEDBACK:
{json.dumps(decision_feedback, indent=2, default=str)}

COMPLETED STEPS:
{json.dumps(state.completed_steps, indent=2, default=str)}

CURRENT ITERATION:
{state.iteration_count}

IMPORTANT DECISION RULES:

1. Review all previous tool results before selecting an action.
2. A successful tool result is useful evidence. Do not ignore it.
3. Never repeat an identical tool call with identical arguments.
4. Never select an action listed in BLOCKED ACTIONS.
5. If a directory has already been listed successfully, do not
   list that same directory again without a specific reason.
6. If a file does not appear in a directory listing, use the
   appropriate tool to create or inspect it. Do not keep listing
   the same directory.
7. After a duplicate action is blocked, select a DIFFERENT
   useful action or finish if the objective is already satisfied.
8. If a tool returns an error, understand the error before
   selecting another action.
9. Use only registered tools and exact parameter names.
10. Execute only one tool per decision.
11. Do not invent tool results or claim an operation succeeded
    without tool confirmation.
12. FINISH only when the objective is satisfied.
13. If the objective cannot be completed with available tools,
    do not falsely claim success.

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
    "result": "The requested task has been completed.",
    "reason": "The required operations were successfully executed."
}}

Return valid JSON only.
Do not include Markdown fences.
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
            raise ValueError(
                "Decision must be a JSON object."
            )

        action = decision.get("action")

        if action not in ("USE_TOOL", "FINISH"):
            raise ValueError(
                f"Invalid action: {action}"
            )

        if action == "USE_TOOL":

            tool_name = decision.get("tool")
            arguments = decision.get("arguments")

            registered_names = {
                tool["name"]
                for tool in available_tools
            }

            if tool_name not in registered_names:
                raise ValueError(
                    f"Unknown tool: {tool_name}"
                )

            if not isinstance(arguments, dict):
                raise ValueError(
                    "Tool arguments must be a dictionary."
                )

            decision.setdefault(
                "description",
                tool_name,
            )

            if not isinstance(decision["description"], str):
                raise ValueError(
                    "Tool description must be a string."
                )

        if action == "FINISH":

            if not isinstance(decision.get("result"), str):
                raise ValueError(
                    "FINISH must include a string result."
                )

            if not decision["result"].strip():
                raise ValueError(
                    "FINISH result cannot be empty."
                )

        return decision
