
import json

from sage.agents.developer import DeveloperAgent
from sage.core.orchestrator import Orchestrator
from sage.sandbox.manager import SandboxManager


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def generate(self, prompt):
        return self.response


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
    def __init__(self, approved=True):
        self.approved = approved
        self.requests = []

    def request_approval(self, tool_name, arguments):
        self.requests.append({
            "tool_name": tool_name,
            "arguments": arguments,
        })
        return self.approved


def create_llm_response():
    proposal = {
        "status": "success",
        "summary": "Create a calculator module with an add function.",
        "reasoning": "The requested addition functionality is implemented.",
        "changes": [
            {
                "path": "calculator.py",
                "action": "create",
                "content": (
                    "def add(a, b):\n"
                    "    return a + b\n"
                ),
                "reason": "Add the calculator addition function.",
            }
        ],
        "tests": [
            {
                "path": "tests/test_calculator.py",
                "description": "Verify the add function.",
            }
        ],
        "warnings": [],
    }

    return json.dumps(proposal)


def create_project(project_root):
    tests_directory = project_root / "tests"
    tests_directory.mkdir(parents=True)

    test_file = tests_directory / "test_calculator.py"

    test_file.write_text(
        "from calculator import add\n\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )


def test_developer_agent_full_workflow(tmp_path):
    project_root = tmp_path / "original_project"
    sandbox_root = tmp_path / "sandboxes"

    project_root.mkdir()
    create_project(project_root)

    sandbox_manager = SandboxManager(
        sandbox_root=str(sandbox_root)
    )

    developer_agent = DeveloperAgent(
        llm=FakeLLM(create_llm_response())
    )

    approval_manager = FakeApprovalManager(approved=True)

    orchestrator = Orchestrator(
        decision_engine=FakeDecisionEngine(),
        sandbox_manager=sandbox_manager,
        registry_factory=lambda workspace: FakeRegistry(),
        project_root=str(project_root),
        approval_manager=approval_manager,
        developer_agent=developer_agent,
    )

    state = orchestrator.start_task(
        "Create calculator.py with an add function."
    )

    assert state.context["developer_proposal"]["status"] == "success"
    assert state.context["proposal_execution"]["success"] is True

    test_results = state.context["test_results"]

    assert test_results["success"] is True
    assert test_results["summary"]["total"] == 1
    assert test_results["summary"]["passed"] == 1

    assert (
        state.context["evaluation_decision"]["decision"]
        == "ACCEPT"
    )

    assert len(approval_manager.requests) == 1
    assert (
        approval_manager.requests[0]["tool_name"]
        == "apply_patch"
    )

    original_calculator = project_root / "calculator.py"

    assert original_calculator.is_file()

    content = original_calculator.read_text(encoding="utf-8")

    assert "def add(a, b):" in content
    assert "return a + b" in content

    assert state.status == "completed"

    assert state.context["patch_application"]["applied"] == [
        "calculator.py"
    ]
