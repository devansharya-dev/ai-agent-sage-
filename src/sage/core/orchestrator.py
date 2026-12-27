
import json

from sage.core.state import AgentState
from sage.core.decision_engine import DecisionEngine
from sage.tools.registry import ToolRegistry


class Orchestrator:

    def __init__(
        self,
        decision_engine: DecisionEngine,
        registry: ToolRegistry
    ):
        self.decision_engine = decision_engine
        self.registry = registry

    def start_task(self, objective: str) -> AgentState:

        state = AgentState(
            task_id="task_001",
            objective=objective
        )

        state.update_status("running")

        executed_actions = set()

        try:
            available_tools = self.registry.list_tools()

            state.context["available_tools"] = available_tools
            state.context["blocked_actions"] = []

            while state.iteration_count < state.max_iterations:

                decision = self.decision_engine.decide(
                    state,
                    available_tools
                )

                state.increment_iteration()
                state.record_decision(decision)

                if decision["action"] == "FINISH":

                    state.result = decision["result"]
                    state.update_status("completed")
                    break

                tool_name = decision["tool"]
                arguments = decision["arguments"]

                self.registry.validate(
                    tool_name,
                    arguments
                )

                action_key = (
                    tool_name,
                    json.dumps(arguments, sort_keys=True)
                )

                if action_key in executed_actions:

                    blocked = {
                        "tool": tool_name,
                        "arguments": arguments,
                        "reason": "This exact tool call was already executed."
                    }

                    state.context["blocked_actions"].append(blocked)

                    state.add_history(
                        action="duplicate_action_blocked",
                        details=blocked
                    )

                    print("\nDUPLICATE ACTION BLOCKED:", blocked)

                    continue

                state.current_step = decision["description"]

                result = self.registry.execute(
                    tool_name,
                    **arguments
                )

                executed_actions.add(action_key)

                state.record_tool_result(
                    tool_name=tool_name,
                    arguments=arguments,
                    result=result
                )

                state.complete_step(
                    decision["description"]
                )

            else:
                state.update_status("max_iterations_reached")
                state.error = "Maximum iteration limit reached."

        except Exception as error:

            state.update_status("failed")
            state.error = str(error)

            state.add_history(
                action="execution_failed",
                details=str(error)
            )

        return state
