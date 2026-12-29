
from pathlib import Path
import uuid

from sage.core.approval import ApprovalManager
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.llm.ollama_client import OllamaClient
from sage.sandbox.manager import SandboxManager
from sage.tools.filesystem import FilesystemTool
from sage.tools.registry import ToolRegistry


PROJECT_ROOT = Path(r"D:\ai-agent")
SANDBOX_ROOT = Path(r"D:\sage-sandboxes")

# A fresh target for every test run.
TARGET_FILE = f"data/sage_test_{uuid.uuid4().hex[:8]}.txt"

CONTENT = (
    "SAGE created this file inside its sandbox.\n"
    "The original project was not modified."
)


def create_sandbox_registry(workspace_path: str):

    filesystem = FilesystemTool(workspace_path)

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=ApprovalManager(),
    )

    registry.register(
        "list_files",
        "List files inside a directory.",
        filesystem.list_files,
        permission="read",
    )

    registry.register(
        "read_file",
        "Read a non-sensitive file.",
        filesystem.read_file,
        permission="read",
    )

    registry.register(
        "create_file",
        "Create a new file using relative path and content.",
        filesystem.create_file,
        permission="write",
    )

    registry.register(
        "update_file",
        "Replace contents of an existing file.",
        filesystem.update_file,
        permission="write",
    )

    return registry


def print_section(title):
    print(f"\n{'=' * 10} {title} {'=' * 10}")


def main():

    print_section("SAGE SANDBOX INTEGRATION TEST")

    original_file = PROJECT_ROOT / TARGET_FILE

    print("Target:", TARGET_FILE)
    print("Original exists before task:", original_file.exists())

    if original_file.exists():
        raise RuntimeError(
            "Test target unexpectedly exists. Generate a new target."
        )

    sandbox_manager = SandboxManager(
        str(SANDBOX_ROOT)
    )

    llm = OllamaClient()
    decision_engine = DecisionEngine(llm)

    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry_factory=create_sandbox_registry,
        sandbox_manager=sandbox_manager,
        project_root=str(PROJECT_ROOT),
    )

    objective = f"""
    Create a new file at {TARGET_FILE}.

    Exact content:

    {CONTENT}

    Instructions:
    - Use create_file.
    - Do not use update_file.
    - Do not overwrite existing files.
    - list_files accepts directories only.
    - Do not pass a file path to list_files.
    - If a tool returns an error, read the error.
    - Do not claim success without tool confirmation.
    """

    result = orchestrator.start_task(objective)

    print_section("EXECUTION RESULT")

    print("Status:", result.status)
    print("Iterations:", result.iteration_count)
    print("Result:", result.result)
    print("Error:", result.error)

    workspace_path = result.context.get("sandbox_path")

    print_section("SANDBOX")

    print("Workspace:", workspace_path)

    print_section("DECISION HISTORY")

    for decision in result.decisions:
        print(decision)

    print_section("TOOL RESULTS")

    for tool_result in result.tool_results:
        print(tool_result)

    print_section("TOOL ERRORS")

    for error in result.context.get("tool_errors", []):
        print(error)

    print_section("AUTOMATIC VALIDATION")

    validation = result.context.get("sandbox_validation")

    if validation:
        print("Valid:", validation["valid"])
        print("Files checked:", validation["checked_count"])
        print("Errors:", validation["error_count"])

        for error in validation["errors"]:
            print(error)
    else:
        print("Validation was not executed.")

    print_section("AUTOMATED TESTING")

    test_results = result.context.get("test_results")

    if test_results:
        print("Success:", test_results.get("success"))
        print("Skipped:", test_results.get("skipped", False))
        print("Summary:", test_results.get("summary"))
        print("Reason:", test_results.get("skip_reason", "N/A"))
    else:
        print("Automated testing was not executed.")

    print_section("DETECTED CHANGES")

    for change in result.context.get("sandbox_changes", []):
        print(change)

    print_section("GENERATED DIFFS")

    for item in result.context.get("sandbox_diffs", []):
        print("\nFile:", item["path"])
        print("Status:", item["status"])
        print(item["diff"])

    print_section("PATCH APPLICATION")

    patch_result = result.context.get("patch_application")

    if patch_result:
        print("Success:", patch_result["success"])
        print("Applied:", patch_result["applied"])
        print("Rejected:", patch_result["rejected"])
        print("Backup:", patch_result["backup_directory"])
    else:
        print("Patch application was not executed.")

    print_section("ISOLATION VERIFICATION")

    if not workspace_path:
        print("No sandbox workspace was created.")
        return

    sandbox_file = Path(workspace_path) / TARGET_FILE

    sandbox_exists = sandbox_file.exists()
    original_exists = original_file.exists()

    print("Sandbox file exists:", sandbox_exists)
    print("Original file exists:", original_exists)

    content_matches = False

    if sandbox_exists:
        actual_content = sandbox_file.read_text(
            encoding="utf-8"
        )

        content_matches = (
            actual_content.strip() == CONTENT.strip()
        )

        print("Sandbox content matches:", content_matches)

    if result.status == "completed":

        assert sandbox_exists, (
            "Expected file to exist in sandbox."
        )

        assert original_exists, (
            "Expected approved file to exist in original project."
        )

        assert content_matches, (
            "Sandbox content does not match expected content."
        )

        assert original_file.read_text(
            encoding="utf-8"
        ).strip() == CONTENT.strip()

        assert patch_result is not None
        assert patch_result["success"] is True

        print(
            "PASS: Approved patch exists in original project."
        )

    elif result.status == "failed":

        assert not original_exists, (
            "Original project was unexpectedly modified."
        )

        if sandbox_exists:
            assert content_matches, (
                "Sandbox file content is incorrect."
            )

            print(
                "PASS: Sandbox changes exist, "
                "but original project remains untouched."
            )
        else:
            print(
                "PASS: No sandbox file was created "
                "and original project remains untouched."
            )

        if test_results and test_results.get("success") is False:
            assert patch_result is None, (
                "Patch application should be blocked after test failure."
            )

            print(
                "PASS: Failed automated tests blocked patch application."
            )

    else:
        raise AssertionError(
            f"Unexpected task status: {result.status}"
        )


if __name__ == "__main__":
    main()
