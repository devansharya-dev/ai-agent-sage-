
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


def create_registry(approval_manager):

    execution_log = {
        "list_files": [],
        "read_file": [],
        "search_text": [],
        "create_file": [],
    }

    def list_files(relative_path="."):
        execution_log["list_files"].append(relative_path)

        return {
            "directory": relative_path,
            "files": ["README.md", "main.py"],
        }

    def read_file(relative_path):
        execution_log["read_file"].append(relative_path)

        if relative_path == "missing.py":
            raise FileNotFoundError(
                f"File not found: {relative_path}"
            )

        return {
            "path": relative_path,
            "content": "Sample file content.",
        }

    def search_text(query):
        execution_log["search_text"].append(query)

        return {
            "query": query,
            "matches": [
                {
                    "file": "main.py",
                    "line": 10,
                    "text": "def main():",
                }
            ],
        }

    def create_file(relative_path, content):
        execution_log["create_file"].append({
            "relative_path": relative_path,
            "content": content,
        })

        return {
            "success": True,
            "message": f"File created: {relative_path}",
        }

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=approval_manager,
    )

    registry.register(
        name="list_files",
        description="List project files.",
        function=list_files,
        permission="read",
    )

    registry.register(
        name="read_file",
        description="Read a project file.",
        function=read_file,
        permission="read",
    )

    registry.register(
        name="search_text",
        description="Search text inside project files.",
        function=search_text,
        permission="read",
    )

    registry.register(
        name="create_file",
        description="Create a project file.",
        function=create_file,
        permission="write",
    )

    return registry, execution_log


def main():

    print("\n===== FULL WORKFLOW INTEGRATION TEST =====")

    approval_manager = MockApprovalManager(approved=True)

    llm = MockLLM([

        # Decision 1: Initial read operation.
        """
        {
            "action": "USE_TOOL",
            "tool": "list_files",
            "arguments": {
                "relative_path": "."
            },
            "description": "Inspect project files"
        }
        """,

        # Decision 2: Intentionally failing operation.
        """
        {
            "action": "USE_TOOL",
            "tool": "read_file",
            "arguments": {
                "relative_path": "missing.py"
            },
            "description": "Read the requested file"
        }
        """,

        # Decision 3: Recover using search.
        """
        {
            "action": "USE_TOOL",
            "tool": "search_text",
            "arguments": {
                "query": "def main"
            },
            "description": "Search for the main function"
        }
        """,

        # Decision 4: Request approval for write.
        """
        {
            "action": "USE_TOOL",
            "tool": "create_file",
            "arguments": {
                "relative_path": "approved.txt",
                "content": "Created after human approval."
            },
            "description": "Create an approved file"
        }
        """,

        # Decision 5: Finish.
        """
        {
            "action": "FINISH",
            "result": "Workflow completed. Recovered from the read error and created the approved file.",
            "reason": "All required operations completed successfully."
        }
        """,
    ])

    decision_engine = DecisionEngine(llm)

    registry, execution_log = create_registry(
        approval_manager
    )

    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry=registry,
    )

    state = orchestrator.start_task(
        "Inspect project files, recover from a missing file, "
        "search for the main function, and create approved.txt."
    )

    print("\n========== TEST RESULTS ==========")

    # 1. Workflow must complete.
    assert state.status == "completed", (
        f"Unexpected status: {state.status}. "
        f"Error: {state.error}"
    )

    print("PASS: Complete workflow finished successfully.")

    # 2. Initial read operation.
    assert len(execution_log["list_files"]) == 1

    print("PASS: Initial project inspection executed.")

    # 3. Failed operation.
    assert len(execution_log["read_file"]) == 1

    failed_results = [
        result
        for result in state.tool_results
        if result["tool"] == "read_file"
        and isinstance(result.get("result"), dict)
        and "error" in result["result"]
    ]

    assert len(failed_results) == 1
    assert "File not found" in failed_results[0]["result"]["error"]

    print("PASS: Failed tool execution recorded.")

    # 4. Error feedback.
    assert "tool_errors" in state.context
    assert len(state.context["tool_errors"]) == 1

    recovery_prompt = llm.received_prompts[2]

    assert "tool_error" in recovery_prompt
    assert "File not found" in recovery_prompt

    print("PASS: Failure feedback reached the LLM.")

    # 5. Recovery operation.
    assert len(execution_log["search_text"]) == 1
    assert execution_log["search_text"][0] == "def main"

    print("PASS: Agent recovered using search_text.")

    # 6. Human approval.
    assert len(approval_manager.requests) == 1

    approval_request = approval_manager.requests[0]

    assert approval_request["tool"] == "create_file"
    assert approval_request["arguments"]["relative_path"] == "approved.txt"

    print("PASS: Human approval requested correctly.")

    # 7. Approved write operation.
    assert len(execution_log["create_file"]) == 1

    assert (
        execution_log["create_file"][0]["content"]
        == "Created after human approval."
    )

    print("PASS: Approved write executed exactly once.")

    # 8. Verify successful tool results.
    successful_tools = [
        result["tool"]
        for result in state.tool_results
        if isinstance(result.get("result"), dict)
        and not result["result"].get("error")
    ]

    assert successful_tools == [
        "list_files",
        "search_text",
        "create_file",
    ]

    print("PASS: All successful tool results recorded.")

    # 9. Decision count.
    assert state.iteration_count == 5
    assert llm.call_count == 5

    print("PASS: All five decisions executed.")

    print("\n========== FINAL SUMMARY ==========")
    print("STATUS:", state.status)
    print("ITERATIONS:", state.iteration_count)
    print("LLM CALLS:", llm.call_count)
    print("TOOL EXECUTIONS:", execution_log)
    print("APPROVAL REQUESTS:", len(approval_manager.requests))
    print("TOOL ERRORS:", len(state.context["tool_errors"]))

    print("\nALL FULL WORKFLOW TESTS PASSED")


if __name__ == "__main__":
    main()
