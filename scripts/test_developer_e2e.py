
import subprocess
import sys
import tempfile
from pathlib import Path

from sage.agents.developer import DeveloperAgent
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.llm.ollama_client import OllamaClient
from sage.sandbox.manager import SandboxManager
from sage.tools.registry import ToolRegistry


class ApproveAllApproval:
    """Approve changes only inside this disposable test project."""

    def request_approval(self, tool_name: str, arguments: dict) -> bool:
        print("\n===== TEST APPROVAL =====")
        print("Tool:", tool_name)
        print("Arguments:", arguments)
        print("Decision: APPROVED (disposable fixture only)")
        return True


def create_fixture_project(project_root: Path):
    tests_dir = project_root / "tests"
    tests_dir.mkdir(parents=True)

    test_file = tests_dir / "test_calculator.py"
    test_file.write_text(
        """
import pytest

from calculator import add, subtract, multiply, divide


def test_add():
    assert add(5, 3) == 8


def test_subtract():
    assert subtract(5, 3) == 2


def test_multiply():
    assert multiply(5, 3) == 15


def test_divide():
    assert divide(10, 2) == 5


def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        divide(10, 0)
""".lstrip(),
        encoding="utf-8",
    )


def main():
    print("=" * 55)
    print("SAGE APPROVAL-ACCEPTED END-TO-END TEST")
    print("=" * 55)

    with tempfile.TemporaryDirectory(prefix="sage_e2e_") as temp:
        base_dir = Path(temp)
        project_root = base_dir / "fixture_project"
        sandbox_root = base_dir / "sandboxes"

        project_root.mkdir()
        create_fixture_project(project_root)

        print("\nFixture project:", project_root)

        llm = OllamaClient(model="qwen2.5-coder:7b")
        developer = DeveloperAgent(llm)
        decision_engine = DecisionEngine(llm)
        sandbox_manager = SandboxManager(str(sandbox_root))

        def registry_factory(workspace_path: str):
            return ToolRegistry()

        orchestrator = Orchestrator(
            decision_engine=decision_engine,
            registry_factory=registry_factory,
            sandbox_manager=sandbox_manager,
            project_root=str(project_root),
            approval_manager=ApproveAllApproval(),
            developer_agent=developer,
        )

        objective = """
Implement calculator.py in the project root.

Requirements:
1. Implement add(a, b).
2. Implement subtract(a, b).
3. Implement multiply(a, b).
4. Implement divide(a, b).
5. Division by zero must raise ZeroDivisionError.
6. Use clear function names and type hints.
7. Do not modify existing tests.
8. Do not create unrelated files.
9. Return complete file content.
"""

        print("\n===== STARTING SAGE =====")
        state = orchestrator.start_task(objective)

        print("\n===== ORCHESTRATOR RESULT =====")
        print("Status:", state.status)
        print("Error:", state.error)

        evaluation = state.context.get("evaluation_decision", {})
        patch_result = state.context.get("patch_application", {})

        print("\nEvaluator:", evaluation.get("decision"))
        print("Patch result:", patch_result)

        # Verify the approved patch reached the original fixture.
        calculator_path = project_root / "calculator.py"

        assert evaluation.get("decision") == "ACCEPT", (
            "Evaluator did not ACCEPT the implementation."
        )

        assert state.status == "completed", (
            f"Unexpected state: {state.status}"
        )

        assert calculator_path.is_file(), (
            "Approved calculator.py was not applied."
        )

        assert "calculator.py" in patch_result.get("applied", []), (
            "PatchManager did not report calculator.py as applied."
        )

        # Run tests again against the modified original fixture.
        print("\n===== TESTING MODIFIED ORIGINAL FIXTURE =====")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "tests",
            ],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=120,
        )

        print(result.stdout)

        if result.stderr:
            print(result.stderr)

        assert result.returncode == 0, (
            "Tests failed after applying the approved patch."
        )

        print("\n" + "=" * 55)
        print("APPROVAL-ACCEPTED E2E TEST PASSED")
        print("LLM generated implementation.")
        print("Evaluator accepted implementation.")
        print("Approval granted.")
        print("Patch applied to original fixture.")
        print("Tests passed after patch application.")
        print("=" * 55)


if __name__ == "__main__":
    main()
