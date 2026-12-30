
import tempfile

from pathlib import Path

from sage.core.orchestrator import Orchestrator
from sage.core.decision_engine import DecisionEngine
from sage.sandbox.manager import SandboxManager
from sage.tools.registry import ToolRegistry


PROJECT_ROOT = r"D:\ai-agent"


class MockLLM:

    def __init__(self):
        self.received_prompt = None
        self.calls = 0

    def generate(self, prompt):

        self.received_prompt = prompt
        self.calls += 1

        return """
{
    "action": "FINISH",
    "result": "Project context integration verified.",
    "reason": "The project context was successfully received."
}
"""


def create_registry(workspace_path):

    return ToolRegistry()


def main():

    mock_llm = MockLLM()

    decision_engine = DecisionEngine(mock_llm)

    with tempfile.TemporaryDirectory() as temp_dir:

        sandbox_root = Path(temp_dir) / "sandboxes"

        sandbox_manager = SandboxManager(
            str(sandbox_root)
        )

        orchestrator = Orchestrator(
            decision_engine=decision_engine,
            registry_factory=create_registry,
            sandbox_manager=sandbox_manager,
            project_root=PROJECT_ROOT,
        )

        state = orchestrator.start_task(
            "Understand the architecture of this project."
        )

        print("\n========== INTEGRATION TEST ==========")

        # 1. Verify task execution.
        assert state.status == "completed", (
            f"Task failed: {state.error}"
        )

        print("PASS: Orchestrator completed the task")

        # 2. Verify sandbox creation.
        sandbox_path = state.context.get("sandbox_path")

        assert sandbox_path is not None
        assert Path(sandbox_path).is_dir()

        print("PASS: Sandbox workspace created")

        # 3. Verify Codebase Context generation.
        context = state.context.get("codebase_context")

        assert isinstance(context, dict)
        assert context["analysis"]["analyzed_python_files"] > 0

        print("PASS: Codebase Context generated from sandbox")

        # 4. Verify actual LLM prompt.
        assert mock_llm.calls == 1

        assert "PROJECT CONTEXT:" in mock_llm.received_prompt
        assert "Orchestrator" in mock_llm.received_prompt

        print("PASS: Project context injected into LLM prompt")

        # 5. Verify sandbox validation.
        validation = state.context.get("sandbox_validation")

        assert validation is not None
        assert validation["valid"] is True

        print("PASS: Sandbox syntax validation")

        # 6. Verify patch workflow.
        patch_result = state.context.get("patch_application")

        assert patch_result is not None
        assert patch_result["success"] is True
        assert patch_result["applied"] == []

        print("PASS: No unnecessary project changes applied")

        print("\nFINAL STATUS:", state.status)
        print("ANALYZED FILES:", context["analysis"]["analyzed_python_files"])
        print("LLM CALLS:", mock_llm.calls)

        print("\nALL ORCHESTRATOR CONTEXT TESTS PASSED")

        # Clean up temporary sandbox.
        sandbox_manager.cleanup_workspace(sandbox_path)

        print("PASS: Temporary sandbox cleaned up")


if __name__ == "__main__":
    main()
