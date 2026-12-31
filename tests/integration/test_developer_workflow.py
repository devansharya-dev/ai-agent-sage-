from pathlib import Path

from sage.agents.evaluator import Evaluator
from sage.core.orchestrator import Orchestrator
from sage.evaluation.metrics import Metrics


class FakeSandboxManager:
    def __init__(self, workspace):
        self.workspace = Path(workspace)

    def create_workspace(self, project_path, task_id):
        return self.workspace


class FakeRegistry:
    def list_tools(self):
        return []


class FakeDecisionEngine:
    def build_developer_context(self, state):
        return {
            "project_summary": {
                "project": {"root": state.context["sandbox_path"]},
                "analysis": {"analyzed_python_files": 1},
                "dependencies": {},
            },
            "relevant_files": [
                {
                    "file": "src/app.py",
                    "content": "def old_value():\\n    return 1\\n",
                    "estimated_tokens": 10,
                }
            ],
            "retrieval": {
                "file_count": 1,
                "total_tokens": 10,
                "max_tokens": 6000,
                "remaining_tokens": 5990,
                "skipped_files": [],
            },
        }

class FakeDeveloperAgent:
    def __init__(self, proposal):
        self.proposal = proposal
        self.received_objective = None
        self.received_context = None
        self.received_files = None

    def generate_implementation(
        self,
        objective,
        project_context=None,
        relevant_files=None,
    ):
        self.received_objective = objective
        self.received_context = project_context
        self.received_files = relevant_files
        return self.proposal


class FakeProposalExecutor:
    def __init__(self, result):
        self.result = result
        self.received_proposal = None

    def execute(self, proposal):
        self.received_proposal = proposal
        return self.result


class FakeValidator:
    def validate_workspace(self, workspace_path):
        return {
            "valid": True,
            "checked_count": 2,
            "error_count": 0,
            "errors": [],
        }


class FakeTestRunner:
    def __init__(self, result):
        self.result = result

    def run_tests(self, workspace_path, test_path):
        return self.result


class FakeQualityChecker:
    def inspect_project(self, project_path):
        return {
            "success": True,
            "summary": {
                "files_checked": 2,
                "files_failed": 0,
                "errors": 0,
                "warnings": 0,
                "info": 0,
            },
            "issues": [],
        }


class FakePatchManager:
    def __init__(self):
        self.compare_called = False
        self.apply_called = False
        self.approval_manager_received = None

    def compare_projects(self, original_path, sandbox_path):
        self.compare_called = True
        return [{"path": "src/app.py", "status": "modified"}]

    def generate_diff(self, original_path, sandbox_path, relative_path):
        return "--- old\n+++ new"

    def apply_changes(
        self,
        original_path,
        sandbox_path,
        changes,
        approval_manager,
    ):
        self.apply_called = True
        self.approval_manager_received = approval_manager
        return {
            "success": True,
            "applied": ["src/app.py"],
            "rejected": [],
            "backup_directory": "test-backup",
        }


class FakeApprovalManager:
    pass


def passing_test_result():
    return {
        "success": True,
        "skipped": False,
        "summary": {
            "total": 2,
            "passed": 2,
            "failed": 0,
            "skipped": 0,
            "error": 0,
        },
        "stdout": "",
        "stderr": "",
    }


def proposal(status="success"):
    return {
        "status": status,
        "summary": "Implement the requested change.",
        "reasoning": "The change directly satisfies the objective.",
        "changes": (
            [
                {
                    "path": "src/app.py",
                    "action": "update",
                    "content": "def new_value():\n    return 2\n",
                    "reason": "Update the implementation.",
                }
            ]
            if status == "success"
            else []
        ),
        "tests": [],
        "warnings": [],
    }


def create_orchestrator(
    tmp_path,
    developer_proposal,
    execution_result,
    test_result=None,
):
    original = tmp_path / "original"
    workspace = tmp_path / "sandbox"
    original.mkdir()
    workspace.mkdir()
    (original / "src").mkdir()
    (workspace / "src").mkdir()
    (workspace / "tests").mkdir()
    (original / "src" / "app.py").write_text(
        "def old_value():\n    return 1\n",
        encoding="utf-8",
    )

    approval_manager = FakeApprovalManager()
    developer_agent = FakeDeveloperAgent(developer_proposal)
    proposal_executor = FakeProposalExecutor(execution_result)

    orchestrator = Orchestrator(
        decision_engine=FakeDecisionEngine(),
        sandbox_manager=FakeSandboxManager(workspace),
        registry_factory=lambda path: FakeRegistry(),
        project_root=str(original),
        approval_manager=approval_manager,
        test_runner=FakeTestRunner(test_result or passing_test_result()),
        quality_checker=FakeQualityChecker(),
        metrics=Metrics(),
        evaluator=Evaluator(),
        developer_agent=developer_agent,
        proposal_executor_factory=lambda path: proposal_executor,
    )

    patch_manager = FakePatchManager()
    orchestrator.validator = FakeValidator()
    orchestrator.patch_manager = patch_manager

    return (
        orchestrator,
        developer_agent,
        proposal_executor,
        patch_manager,
        approval_manager,
        original,
    )


def test_developer_proposal_runs_through_evaluation_and_approval(tmp_path):
    execution_result = {
        "success": True,
        "applied": ["src/app.py"],
        "workspace": str(tmp_path / "sandbox"),
        "message": "Proposal applied.",
    }
    (
        orchestrator,
        developer_agent,
        proposal_executor,
        patch_manager,
        approval_manager,
        original,
    ) = create_orchestrator(
        tmp_path,
        proposal(),
        execution_result,
    )

    state = orchestrator.start_task("Update app.py")

    assert developer_agent.received_objective == "Update app.py"
    assert developer_agent.received_context is not None
    assert developer_agent.received_files
    assert proposal_executor.received_proposal["status"] == "success"
    assert state.context["proposal_execution"]["success"] is True
    assert state.context["evaluation_decision"]["decision"] == "ACCEPT"
    assert patch_manager.compare_called is True
    assert patch_manager.apply_called is True
    assert patch_manager.approval_manager_received is approval_manager
    assert state.status == "completed"
    assert (original / "src" / "app.py").read_text(
        encoding="utf-8"
    ) == "def old_value():\n    return 1\n"


def test_clarification_stops_before_proposal_execution_and_finalization(
    tmp_path,
):
    (
        orchestrator,
        developer_agent,
        proposal_executor,
        patch_manager,
        _,
        _,
    ) = create_orchestrator(
        tmp_path,
        proposal(status="needs_clarification"),
        {"success": True, "message": "Should not execute."},
    )

    state = orchestrator.start_task("Implement authentication")

    assert state.status == "needs_clarification"
    assert proposal_executor.received_proposal is None
    assert "developer_proposal" in state.context
    assert "evaluation_decision" not in state.context
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False


def test_proposal_execution_failure_blocks_finalization(tmp_path):
    (
        orchestrator,
        _,
        proposal_executor,
        patch_manager,
        _,
        _,
    ) = create_orchestrator(
        tmp_path,
        proposal(),
        {
            "success": False,
            "message": "Sandbox write failed.",
        },
    )

    state = orchestrator.start_task("Update app.py")

    assert proposal_executor.received_proposal["status"] == "success"
    assert state.status == "failed"
    assert state.error == "Sandbox write failed."
    assert "evaluation_decision" not in state.context
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False


def test_evaluator_rejection_blocks_original_project_application(tmp_path):
    failing_tests = {
        "success": False,
        "skipped": False,
        "summary": {
            "total": 2,
            "passed": 0,
            "failed": 2,
            "skipped": 0,
            "error": 0,
        },
        "stdout": "",
        "stderr": "",
    }
    (
        orchestrator,
        _,
        _,
        patch_manager,
        _,
        _,
    ) = create_orchestrator(
        tmp_path,
        proposal(),
        {
            "success": True,
            "applied": ["src/app.py"],
            "message": "Proposal applied.",
        },
        test_result=failing_tests,
    )

    state = orchestrator.start_task("Update app.py")

    assert state.context["evaluation_decision"]["decision"] == "IMPROVE"
    assert state.status == "failed"
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False
