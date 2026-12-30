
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
        "read_file": 0,
        "list_files": 0,
    }

    def read_file(relative_path):

        execution_counts["read_file"] += 1

        raise FileNotFoundError(
            f"File not found: {relative_path}"
        )

    def list_files(relative_path="."):

        execution_counts["list_files"] += 1

        return {
            "directory": relative_path,
            "files": ["README.md", "main.py"],
        }

    registry = ToolRegistry()

    registry.register(
        name="read_file",
        description="Read a project file.",
        function=read_file,
    )

    registry.register(
        name="list_files",
        description="List project files.",
        function=list_files,
    )

    return registry, execution_counts


def main():

    print("\n===== TOOL EXECUTION FAILURE RECOVERY TEST =====")

    llm = MockLLM([

        # Decision 1: This tool will fail.
        """
        {
            "action": "USE_TOOL",
            "tool": "read_file",
            "arguments": {
                "relative_path": "missing.py"
            },
            "description": "Read missing file"
        }
        """,

        # Decision 2: Recover using another tool.
        """
        {
            "action": "USE_TOOL",
            "tool": "list_files",
            "arguments": {
                "relative_path": "."
            },
            "description": "List available project files"
        }
        """,

        # Decision 3: Finish.
        """
        {
            "action": "FINISH",
            "result": "Recovered from the file error and listed project files.",
            "reason": "The alternative tool executed successfully."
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
        "Read the required file and list project files if reading fails."
    )

    print("\n========== TEST RESULTS ==========")

    # 1. Task should recover and complete.
    assert state.status == "completed", (
        f"Unexpected status: {state.status}. "
        f"Error: {state.error}"
    )

    print("PASS: Orchestrator completed after tool failure.")

    # 2. First tool should have executed once.
    assert execution_counts["read_file"] == 1

    print("PASS: Failing tool executed once.")

    # 3. Alternative tool should execute.
    assert execution_counts["list_files"] == 1

    print("PASS: Alternative tool executed successfully.")

    # 4. Error should be recorded in tool results.
    failed_results = [
        result
        for result in state.tool_results
        if isinstance(result.get("result"), dict)
        and "error" in result["result"]
    ]

    assert len(failed_results) == 1

    assert "File not found" in failed_results[0]["result"]["error"]

    print("PASS: Tool execution error recorded.")

    # 5. Error should be recorded in tool_errors.
    tool_errors = state.context["tool_errors"]

    assert len(tool_errors) == 1
    assert "File not found" in tool_errors[0]["error"]

    print("PASS: Tool error stored in AgentState.")

    # 6. LLM should receive the error feedback.
    assert len(llm.received_prompts) == 3

    recovery_prompt = llm.received_prompts[1]

    assert "tool_error" in recovery_prompt
    assert "File not found" in recovery_prompt

    print("PASS: Error feedback reached the LLM.")

    # 7. Verify all decisions.
    assert state.iteration_count == 3
    assert llm.call_count == 3

    print("PASS: Three decisions executed.")

    # 8. Verify successful tool result.
    successful_results = [
        result
        for result in state.tool_results
        if result["tool"] == "list_files"
    ]

    assert len(successful_results) == 1
    assert "README.md" in successful_results[0]["result"]["files"]

    print("PASS: Successful alternative tool result recorded.")

    print("\nFINAL STATUS:", state.status)
    print("ITERATIONS:", state.iteration_count)
    print("LLM CALLS:", llm.call_count)
    print("TOOL EXECUTIONS:", execution_counts)
    print("RECORDED TOOL ERRORS:", len(tool_errors))

    print("\nALL TOOL EXECUTION RECOVERY TESTS PASSED")


if __name__ == "__main__":
    main()
 