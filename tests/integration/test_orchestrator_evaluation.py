
from pathlib import Path

import pytest

from sage.agents.evaluator import Evaluator
from sage.core.orchestrator import Orchestrator
from sage.core.state import AgentState
from sage.evaluation.metrics import Metrics


class FakeValidator:
    def validate_workspace(self, workspace_path):
        return {
            "valid": True,
            "checked_count": 5,
            "error_count": 0,
            "errors": [],
        }


class FakeTestRunner:
    def __init__(self, result):
        self.result = result

    def run_tests(self, workspace_path, test_path):
        return self.result


class FakeQualityChecker:
    def __init__(self, result):
        self.result = result

    def inspect_project(self, project_path):
        return self.result


class FakePatchManager:
    def __init__(self):
        self.compare_called = False
        self.apply_called = False
        self.approval_manager_received = None

    def compare_projects(self, original_path, sandbox_path):
        self.compare_called = True

        return [
            {
                "path": "src/app.py",
                "status": "modified",
            }
        ]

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


def make_test_result(
    total=5,
    passed=5,
    failed=0,
    skipped=0,
    success=True,
):
    return {
        "success": success,
        "skipped": skipped == total and total > 0,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "error": 0,
        },
        "stdout": "",
        "stderr": "",
    }


def make_quality_result(
    success=True,
    errors=0,
    warnings=0,
    issues=None,
):
    return {
        "success": success,
        "summary": {
            "files_checked": 5,
            "files_failed": errors,
            "errors": errors,
            "warnings": warnings,
            "info": 0,
        },
        "issues": issues or [],
    }


def create_orchestrator(
    tmp_path,
    test_result,
    quality_result,
):
    original = tmp_path / "original"
    workspace = tmp_path / "sandbox"

    original.mkdir()
    workspace.mkdir()
    (workspace / "tests").mkdir()

    approval_manager = FakeApprovalManager()

    orchestrator = Orchestrator(
        decision_engine=object(),
        sandbox_manager=object(),
        registry_factory=lambda path: None,
        project_root=str(original),
        approval_manager=approval_manager,
        test_runner=FakeTestRunner(test_result),
        quality_checker=FakeQualityChecker(quality_result),
        metrics=Metrics(),
        evaluator=Evaluator(),
    )

    patch_manager = FakePatchManager()

    orchestrator.validator = FakeValidator()
    orchestrator.patch_manager = patch_manager

    state = AgentState(
        task_id="integration-test",
        objective="Test evaluator integration",
    )

    state.update_status("completed")
    state.context["sandbox_path"] = str(workspace)

    return orchestrator, state, patch_manager, approval_manager


def test_accept_evaluation_reaches_human_approval(tmp_path):
    orchestrator, state, patch_manager, approval_manager = (
        create_orchestrator(
            tmp_path,
            make_test_result(),
            make_quality_result(),
        )
    )

    orchestrator._finalize_sandbox(state, approval_manager)

    assert state.context["evaluation_decision"]["decision"] == "ACCEPT"
    assert patch_manager.compare_called is True
    assert patch_manager.apply_called is True
    assert patch_manager.approval_manager_received is approval_manager
    assert state.status == "completed"


def test_failed_tests_block_patch_application(tmp_path):
    orchestrator, state, patch_manager, approval_manager = (
        create_orchestrator(
            tmp_path,
            make_test_result(
                total=5,
                passed=3,
                failed=2,
                success=False,
            ),
            make_quality_result(),
        )
    )

    orchestrator._finalize_sandbox(state, approval_manager)

    assert state.context["evaluation_decision"]["decision"] == "IMPROVE"
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False
    assert state.status == "failed"


def test_syntax_errors_block_patch_application(tmp_path):
    orchestrator, state, patch_manager, approval_manager = (
        create_orchestrator(
            tmp_path,
            make_test_result(),
            make_quality_result(
                errors=1,
                issues=[
                    {
                        "category": "syntax_error",
                        "message": "Invalid Python syntax",
                    }
                ],
            ),
        )
    )

    orchestrator._finalize_sandbox(state, approval_manager)

    assert state.context["evaluation_decision"]["decision"] == "REJECT"
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False
    assert state.status == "failed"


def test_all_skipped_tests_require_review(tmp_path):
    orchestrator, state, patch_manager, approval_manager = (
        create_orchestrator(
            tmp_path,
            make_test_result(
                total=5,
                passed=0,
                failed=0,
                skipped=5,
                success=True,
            ),
            make_quality_result(),
        )
    )

    orchestrator._finalize_sandbox(state, approval_manager)

    assert state.context["evaluation_decision"]["decision"] == "REVIEW"
    assert patch_manager.compare_called is False
    assert patch_manager.apply_called is False
    assert state.status == "review_required"
