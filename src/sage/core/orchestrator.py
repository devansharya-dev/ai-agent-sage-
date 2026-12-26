# they manages the execution of tasks (agent to agent)


from sage.core.state import AgentState
from sage.core.planner import Planner


class Orchestrator:

    def __init__(self, planner: Planner):
        self.planner = planner

    def start_task(self, objective: str) -> AgentState:

        state = AgentState(
            task_id="task_001",
            objective=objective
        )

        state.update_status("planning")

        try:
            plan = self.planner.create_plan(objective)

            state.context["plan"] = plan
            state.update_status("planned")

            state.add_history(
                action="plan_created",
                details=plan
            )

        except Exception as error:
            state.update_status("failed")
            state.error = str(error)

        return state
