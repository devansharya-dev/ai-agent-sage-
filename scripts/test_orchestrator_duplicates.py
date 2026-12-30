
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
        self.received_prompts = []

    def generate(self, prompt):

        self.received_prompts.append(prompt)

        if self.call_count >= len(self.responses):
            raise RuntimeError("MockLLM ran out of responses.")

        response = self.responses[self.call_count]
        self.call_count += 1

        return response


def create_registry():

    execution_counts = {
        "list_files": 0,
        "search_text": 0,
    }

    def list_files(relative_path="."):

        execution_counts["list_files"] += 1

        return {
            "directory": relative_path,
            "files": ["README.md", "main.py"],
        }

    def search_text(query):

        execution_counts["search_text"] += 1

        return {
            "query": query,
            "matches": [
                {
                    "file": "main.py",
                    "line": 10,
                }
            ],
        }

    registry = ToolRegistry()

    registry.register(
        name="list_files",
        description="List project files.",
        function=list_files,
    )

    registry.register(
        name="search_text",
        description="Search text inside project files.",
        function=search_text,
    )

    return registry, execution_counts


def main():

    print("\n===== ORCHESTRATOR DUPLICATE TEST =====")

    llm = MockLLM([
        # Decision 1: First list_files call.
        """
        {
            "action": "USE_TOOL",
            "tool": "list_files",
            "arguments": {
                "relative_path": "."
            },
            "description": "List project files"
        }
        """,

        # Decision 2: Repeat the exact same call.
        """
        {
            "action": "USE_TOOL",
            "tool": "list_files",
            "arguments": {
                "relative_path": "."
            },
            "description": "List project files again"
        }
        """,

        # Decision 3: Choose a different useful tool.
        """
        {
            "action": "USE_TOOL",
            "tool": "search_text",
            "arguments": {
                "query": "main"
            },
            "description": "Search for main"
        }
        """,

        # Decision 4: Finish.
        """
        {
            "action": "FINISH",
            "result": "Task completed after recovering from duplicate action.",
            "reason": "The required operations were completed."
        }
        """,
    ])

    decision_engine = DecisionEngine(llm)

    registry, execution_counts = create_registry()

    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry=registry,
    )

    state = orchestrator.start_task(
        "List the project files and search for main."
    )

    print("\n========== TEST RESULTS ==========")

    # 1. Task should complete.
    assert state.status == "completed", (
        f"Unexpected status: {state.status}. "
        f"Error: {state.error}"
    )

    print("PASS: Orchestrator completed the task.")

    # 2. First list_files call should execute only once.
    assert execution_counts["list_files"] == 1

    print("PASS: First list_files call executed.")

    # 3. Duplicate must not execute.
    assert execution_counts["list_files"] == 1

    print("PASS: Duplicate list_files call was blocked.")

    # 4. Different tool should execute.
    assert execution_counts["search_text"] == 1

    print("PASS: Different tool executed successfully.")

    # 5. Verify duplicate feedback was recorded.
    duplicate_history = [
        item
        for item in state.execution_history
        if item["action"] == "duplicate_action_blocked"
    ]

    assert len(duplicate_history) == 1

    print("PASS: Duplicate action recorded in execution history.")

    # 6. Verify feedback reached the LLM.
    assert len(llm.received_prompts) == 4

    duplicate_feedback_prompt = llm.received_prompts[2]

    assert "duplicate_action" in duplicate_feedback_prompt
    assert "already attempted" in duplicate_feedback_prompt

    print("PASS: Duplicate feedback reached the LLM.")

    # 7. Verify both successful tool results.
    assert len(state.tool_results) == 2

    print("PASS: Two successful tool results recorded.")

    # 8. Verify iteration count.
    assert state.iteration_count == 4

    print("PASS: Four decisions executed.")

    print("\nFINAL STATUS:", state.status)
    print("ITERATIONS:", state.iteration_count)
    print("LLM CALLS:", llm.call_count)
    print("TOOL EXECUTIONS:", execution_counts)
    print("DUPLICATE BLOCKS:", len(duplicate_history))

    print("\nALL ORCHESTRATOR DUPLICATE TESTS PASSED")


if __name__ == "__main__":
    main()
