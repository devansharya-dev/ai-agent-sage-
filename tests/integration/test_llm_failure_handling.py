
import json

from sage.agents.developer import DeveloperAgent
from sage.core.orchestrator import Orchestrator
from sage.sandbox.manager import SandboxManager


class FailingSequenceFakeLLM:
    """Returns a faulty implementation, then simulates Ollama failure."""

    def __init__(self):
        self.call_count = 0

    def generate(self, prompt):
        self.call_count += 1

        if self.call_count == 1:
            proposal = {
                "status": "success",
                "summary": "Initial calculator implementation",
                "reasoning": "Initial implementation for testing.",
                "changes": [
                    {
                        "path": "calculator.py",
                        "action": "create",
                        "content": (
                            "def add(a, b):\n"
                            "    return a - b\n"
                        ),
                        "reason": "Initial implementation.",
                    }
                ],
                "tests": [],
                "warnings": [],
            }

            return json.dumps(proposal)

        raise ConnectionError(
            "Simulated Ollama connection failure."
        )


class FakeDecisionEngine:
    def build_developer_context(self, state):
        return {
            "project_summary": {
                "root": state.context["sandbox_path"],
                "language": "Python",
            },
            "relevant_files": [],
            "retrieval": {
                "files": [],
                "file_count": 0,
            },
        }


class FakeRegistry:
    def list_tools(self):
        return []


class FakeApprovalManager:
    def __init__(self):
        self.requests = []

    def request_approval(self, tool_name, arguments):
        self.requests.append({
            "tool_name": tool_name,
            "arguments": arguments,
        })
        return True


def test_ollama_failure_during_improvement_does_not_apply_changes(
    tmp_path,
):
    original_project = tmp_path / "original_project"
    sandbox_root = tmp_path / "sandboxes"

    original_project.mkdir()

    tests_directory = original_project / "tests"
    tests_directory.mkdir()

    (tests_directory / "test_calculator.py").write_text(
        "from calculator import add\n\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )

    llm = FailingSequenceFakeLLM()

    developer_agent = DeveloperAgent(llm=llm)

    approval_manager = FakeApprovalManager()

    orchestrator = Orchestrator(
        decision_engine=FakeDecisionEngine(),
        sandbox_manager=SandboxManager(
            sandbox_root=str(sandbox_root)
        ),
        registry_factory=lambda workspace: FakeRegistry(),
        project_root=str(original_project),
        approval_manager=approval_manager,
        developer_agent=developer_agent,
    )

    state = orchestrator.start_task(
        "Implement a calculator with an add function."
    )

    # Initial implementation succeeds, improvement request fails.
    assert llm.call_count == 2

    # Evaluator must have requested improvement first.
    assert (
        state.context["evaluation_decision"]["decision"]
        == "IMPROVE"
    )

    # Orchestrator catches the LLM failure.
    assert state.status == "failed"
    assert "Simulated Ollama connection failure" in state.error

    # Failure is recorded in execution history.
    assert any(
        item["action"] == "execution_failed"
        for item in state.execution_history
    )

    # Original project must remain unchanged.
    assert not (original_project / "calculator.py").exists()

    # No approval or patch application should happen.
    assert approval_manager.requests == []
    assert "patch_application" not in state.context
