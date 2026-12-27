
from sage.core.state import AgentState


state = AgentState(
    task_id="task_001",
    objective="Understand a Python project"
)

state.update_status("running")

state.increment_iteration()

state.record_decision({
    "action": "USE_TOOL",
    "tool": "list_files"
})

state.record_tool_result(
    tool_name="list_files",
    arguments={"relative_path": "."},
    result=["main.py", "README.md"]
)

state.complete_step("List project files")

print("Status:", state.status)
print("Iterations:", state.iteration_count)
print("Decisions:", state.decisions)
print("Tool Results:", state.tool_results)
print("Completed:", state.completed_steps)
print("History:", state.execution_history)
