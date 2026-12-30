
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


class MockApprovalManager:

    def __init__(self, approved=True):
        self.approved = approved
        self.requests = []

    def request_approval(self, tool_name, arguments):

        self.requests.append({
            "tool": tool_name,
            "arguments": arguments,
        })

        return self.approved


def main():

    print("\n===== SUCCESSFUL APPROVAL TEST =====")

    execution_log = []

    def create_file(relative_path, content):

        execution_log.append({
            "relative_path": relative_path,
            "content": content,
        })

        return {
            "success": True,
            "message": f"File created: {relative_path}",
        }

    approval_manager = MockApprovalManager(approved=True)

    llm = MockLLM([
        """
        {
            "action": "USE_TOOL",
            "tool": "create_file",
            "arguments": {
                "relative_path": "approved.txt",
                "content": "Approved by human."
            },
            "description": "Create approved file"
        }
        """,
        """
        {
            "action": "FINISH",
            "result": "File creation completed successfully.",
            "reason": "The approved operation executed successfully."
        }
        """
    ])

    engine = DecisionEngine(llm)

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=approval_manager,
    )

    registry.register(
        name="create_file",
        description="Create a project file.",
        function=create_file,
        permission="write",
    )

    orchestrator = Orchestrator(
        decision_engine=engine,
        registry=registry,
    )

    state = orchestrator.start_task(
        "Create approved.txt with the requested content."
    )

    print("\n========== TEST RESULTS ==========")

    # 1. Task should complete.
    assert state.status == "completed", (
        f"Unexpected status: {state.status}. "
        f"Error: {state.error}"
    )

    print("PASS: Task completed successfully.")

    # 2. Approval must be requested once.
    assert len(approval_manager.requests) == 1

    print("PASS: Human approval requested exactly once.")

    # 3. Correct approval details.
    request = approval_manager.requests[0]

    assert request["tool"] == "create_file"
    assert request["arguments"]["relative_path"] == "approved.txt"

    print("PASS: Correct tool and arguments sent for approval.")

    # 4. Actual function executes once.
    assert len(execution_log) == 1

    print("PASS: Approved write executed exactly once.")

    # 5. Verify written content passed to function.
    assert execution_log[0]["content"] == "Approved by human."

    print("PASS: Correct content passed to write function.")

    # 6. Verify result recorded.
    assert len(state.tool_results) == 1

    result = state.tool_results[0]

    assert result["tool"] == "create_file"
    assert result["result"]["success"] is True

    print("PASS: Successful tool result recorded.")

    # 7. Verify decisions.
    assert state.iteration_count == 2
    assert llm.call_count == 2

    print("PASS: Two decisions executed.")

    print("\nFINAL STATUS:", state.status)
    print("APPROVAL REQUESTS:", len(approval_manager.requests))
    print("WRITE EXECUTIONS:", len(execution_log))
    print("LLM CALLS:", llm.call_count)

    print("\nALL SUCCESSFUL APPROVAL TESTS PASSED")


if __name__ == "__main__":
    main()
