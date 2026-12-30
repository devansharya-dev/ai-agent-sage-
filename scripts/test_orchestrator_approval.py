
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

    def __init__(self, response):
        self.response = response
        self.call_count = 0

    def generate(self, prompt):
        self.call_count += 1
        return self.response


class MockApprovalManager:

    def __init__(self, approved=False):
        self.approved = approved
        self.requests = []

    def request_approval(self, tool_name, arguments):
        self.requests.append({
            "tool": tool_name,
            "arguments": arguments,
        })

        return self.approved


def create_write_decision():

    return """
    {
        "action": "USE_TOOL",
        "tool": "create_file",
        "arguments": {
            "relative_path": "unauthorized.txt",
            "content": "This should never be written."
        },
        "description": "Create a file"
    }
    """


def test_permission_not_granted():

    print("\n===== TEST 1: PERMISSION NOT GRANTED =====")

    execution_count = {"writes": 0}

    def create_file(relative_path, content):
        execution_count["writes"] += 1
        return True

    llm = MockLLM(create_write_decision())
    engine = DecisionEngine(llm)

    registry = ToolRegistry(
        allowed_permissions={"read"}
    )

    registry.register(
        name="create_file",
        description="Create a file.",
        function=create_file,
        permission="write",
    )

    orchestrator = Orchestrator(
        decision_engine=engine,
        registry=registry,
    )

    state = orchestrator.start_task("Create a file.")

    assert state.status == "failed"
    print("PASS: Task rejected without write permission.")

    assert execution_count["writes"] == 0
    print("PASS: Write function was never executed.")

    assert "Permission denied" in state.error
    print("PASS: Permission error recorded.")

    assert llm.call_count == 1
    print("PASS: No unauthorized retry occurred.")


def test_human_approval_rejected():

    print("\n===== TEST 2: HUMAN APPROVAL REJECTED =====")

    execution_count = {"writes": 0}

    def create_file(relative_path, content):
        execution_count["writes"] += 1
        return True

    approval_manager = MockApprovalManager(approved=False)

    llm = MockLLM(create_write_decision())
    engine = DecisionEngine(llm)

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=approval_manager,
    )

    registry.register(
        name="create_file",
        description="Create a file.",
        function=create_file,
        permission="write",
    )

    orchestrator = Orchestrator(
        decision_engine=engine,
        registry=registry,
    )

    state = orchestrator.start_task("Create a file.")

    assert state.status == "failed"
    print("PASS: Task stopped after approval rejection.")

    assert len(approval_manager.requests) == 1
    print("PASS: Approval request was generated.")

    assert execution_count["writes"] == 0
    print("PASS: Rejected write was never executed.")

    assert "Human approval rejected" in state.error
    print("PASS: Approval rejection recorded.")

    assert llm.call_count == 1
    print("PASS: No unauthorized retry occurred.")


def main():

    test_permission_not_granted()
    test_human_approval_rejected()

    print("\n======================================")
    print("ALL APPROVAL SECURITY TESTS PASSED")
    print("======================================")


if __name__ == "__main__":
    main()
