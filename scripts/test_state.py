
from sage.core.state import AgentState

state = AgentState(
    task_id="task_001",
    objective="Understand a Python project"
)

state.update_status("running")
state.current_step = "Scanning project files"

state.add_history(
    "scan_project",
    "Project scanning started"
)

state.complete_step("Scanning project files")

print("Objective:", state.objective)
print("Status:", state.status)
print("Completed:", state.completed_steps)
print("History:", state.execution_history)
