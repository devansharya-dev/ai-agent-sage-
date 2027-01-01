
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
import uuid


@dataclass
class AgentState:
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    objective: str = ""
    status: str = "pending"
    current_step: str | None = None

    completed_steps: list = field(default_factory=list)
    execution_history: list = field(default_factory=list)

    context: dict = field(default_factory=dict)
    decisions: list = field(default_factory=list)
    tool_results: list = field(default_factory=list)

    iteration_count: int = 0
    max_iterations: int = 10

    retry_count: int = 0
    successful_retries: int = 0
    failed_retries: int = 0
    last_retry_error: str | None = None

    result: Any = None
    error: str | None = None
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    def add_history(self, action: str, details: dict | None = None):
        self.execution_history.append({
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "details": details or {},
        })

    def record_decision(self, decision: dict):
        self.decisions.append(decision)

    def record_tool_result(self, tool_name: str, result: Any):
        self.tool_results.append({
            "tool": tool_name,
            "result": result,
        })

    def increment_iteration(self):
        self.iteration_count += 1

    def update_status(self, status: str):
        self.status = status

    def complete_step(self, step: str):
        self.completed_steps.append(step)

    def record_retry_failure(self, error: Exception):
        self.retry_count += 1
        self.failed_retries += 1
        self.last_retry_error = str(error)

        self.add_history(
            "retry_failed",
            {
                "retry_count": self.retry_count,
                "error": str(error),
            },
        )

    def record_retry_success(self):
        self.retry_count += 1
        self.successful_retries += 1

        self.add_history(
            "retry_succeeded",
            {
                "retry_count": self.retry_count,
            },
        )
