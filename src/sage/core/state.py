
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

    def complete_step(self, step: str):
        self.completed_steps.append(step)
        self.current_step = ""

    def update_status(self, status: str):
        self.status = status

