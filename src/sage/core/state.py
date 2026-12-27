
from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timezone


@dataclass
class AgentState:

    task_id: str
    objective: str

    status: str = "pending"
    current_step: str = ""

    completed_steps: list[str] = field(default_factory=list)
    execution_history: list[dict[str, Any]] = field(default_factory=list)

    context: dict[str, Any] = field(default_factory=dict)

    decisions: list[dict[str, Any]] = field(default_factory=list)
    tool_results: list[dict[str, Any]] = field(default_factory=list)

    iteration_count: int = 0
    max_iterations: int = 10

    result: str | None = None
    error: str | None = None

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def add_history(self, action: str, details: Any):
        self.execution_history.append({
            "action": action,
            "details": details,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    def record_decision(self, decision: dict[str, Any]):
        self.decisions.append(decision)

        self.add_history(
            action="agent_decision",
            details=decision
        )

    def record_tool_result(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        result: Any
    ):
        tool_result = {
            "tool": tool_name,
            "arguments": arguments,
            "result": result
        }

        self.tool_results.append(tool_result)

        self.add_history(
            action="tool_executed",
            details=tool_result
        )

    def increment_iteration(self):
        self.iteration_count += 1

    def complete_step(self, step: str):
        self.completed_steps.append(step)
        self.current_step = ""

    def update_status(self, status: str):
        self.status = status
