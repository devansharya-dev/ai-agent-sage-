
from sage.core.state import AgentState
from sage.core.planner import Planner
from sage.tools.registry import ToolRegistry


class Orchestrator:

    def __init__(self, planner: Planner, registry: ToolRegistry):
        self.planner = planner
        self.registry = registry

    def start_task(self, objective: str) -> AgentState:

        state = AgentState(
            task_id="task_001",
            objective=objective
        )

        state.update_status("planning")

        try:
            available_tools = self.registry.list_tools()

            state.context["available_tools"] = available_tools

            plan = self.planner.create_plan(
                objective,
                available_tools
            )

            state.context["plan"] = plan
            state.update_status("executing")

            for step in plan:

                tool_name = step["tool"]
                arguments = step["arguments"]

                state.current_step = step["description"]

                result = self.registry.execute(
                    tool_name,
                    **arguments
                )

                state.context.setdefault("results", []).append({
                    "step_id": step["step_id"],
                    "tool": tool_name,
                    "result": result
                })

                state.complete_step(step["description"])

                state.add_history(
                    action="tool_executed",
                    details={
                        "tool": tool_name,
                        "result": result
                    }
                )

            state.update_status("completed")

        except Exception as error:
            state.update_status("failed")
            state.error = str(error)

        return state
