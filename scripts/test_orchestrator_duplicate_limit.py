
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from sage.core.orchestrator import Orchestrator
from sage.core.decision_engine import DecisionEngine
from sage.tools.registry import ToolRegistry


class MockLLM:

    def __init__(self, responses):
        self.responses = responses
        self.call_count = 0

    def generate(self, prompt):

        if self.call_count >= len(self.responses):
            raise RuntimeError("MockLLM ran out of responses.")

        response = self.responses[self.call_count]
        self.call_count += 1

        return response


def main():

    print("\n===== DUPLICATE LIMIT TEST =====")

    # First call executes.
    # Next three calls repeat the exact same action.
    repeated_decision = """
    {
        "action": "USE_TOOL",
        "tool": "list_files",
        "arguments": {
            "relative_path": "."
        },
        "description": "List project files"
    }
    """

    llm = MockLLM([
        repeated_decision,
        repeated_decision,
        repeated_decision,
        repeated_decision,
    ])

    decision_engine = DecisionEngine(llm)

    execution_count = {
        "list_files": 0
    }

    def list_files(relative_path="."):

        execution_count["list_files"] += 1

        return {
            "files": ["README.md", "main.py"]
        }

    registry = ToolRegistry()

    registry.register(
        name="list_files",
        description="List project files.",
        function=list_files,
    )

    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry=registry,
    )

    state = orchestrator.start_task(
        "List the project files."
    )

    print("\n========== TEST RESULTS ==========")

    # 1. Task must fail after repeated duplicates.
    assert state.status == "failed", (
        f"Expected failed, got {state.status}"
    )

    print("PASS: Task stopped after repeated duplicate calls.")

    # 2. Only the first tool call should execute.
    assert execution_count["list_files"] == 1

    print("PASS: Duplicate calls did not execute the tool.")

    # 3. Three consecutive duplicates must be blocked.
    duplicate_events = [
        item
        for item in state.execution_history
        if item["action"] == "duplicate_action_blocked"
    ]

    assert len(duplicate_events) == 3

    print("PASS: Three duplicate attempts were blocked.")

    # 4. Verify the correct error.
    assert "Repeated duplicate tool calls detected" in state.error

    print("PASS: Correct failure reason recorded.")

    # 5. Verify LLM call count.
    assert llm.call_count == 4

    print("PASS: LLM called four times.")

    # 6. Verify iteration count.
    assert state.iteration_count == 4

    print("PASS: Iteration count is correct.")

    # 7. Verify duplicate feedback count.
    assert len(state.context["blocked_actions"]) == 3

    print("PASS: All blocked actions recorded.")

    print("\nFINAL STATUS:", state.status)
    print("ITERATIONS:", state.iteration_count)
    print("LLM CALLS:", llm.call_count)
    print("TOOL EXECUTIONS:", execution_count)
    print("DUPLICATE BLOCKS:", len(duplicate_events))
    print("ERROR:", state.error)

    print("\nALL DUPLICATE LIMIT TESTS PASSED")


if __name__ == "__main__":
    main()

