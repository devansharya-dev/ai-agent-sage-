
from pathlib import Path

from sage.core.approval import ApprovalManager
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.llm.ollama_client import OllamaClient
from sage.sandbox.manager import SandboxManager
from sage.tools.filesystem import FilesystemTool
from sage.tools.registry import ToolRegistry


PROJECT_ROOT = Path(r"D:\ai-agent")
SANDBOX_ROOT = Path(r"D:\sage-sandboxes")

TARGET_FILE = "data/sage_sandbox_created_demo.txt"

CONTENT = (
    "SAGE created this file inside its sandbox.\n"
    "The original project was not modified."
)


def create_sandbox_registry(workspace_path: str):

    filesystem = FilesystemTool(workspace_path)

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=ApprovalManager()
    )

    registry.register(
        "list_files",
        "List files inside a directory. "
        "The path must point to a directory, not a file.",
        filesystem.list_files,
        permission="read"
    )

    registry.register(
        "read_file",
        "Read a non-sensitive file using its relative file path.",
        filesystem.read_file,
        permission="read"
    )

    registry.register(
        "create_file",
        "Create a new file using a relative file path and content.",
        filesystem.create_file,
        permission="write"
    )

    registry.register(
        "update_file",
        "Replace the contents of an existing file.",
        filesystem.update_file,
        permission="write"
    )

    return registry


def print_section(title):

    print(f"\n{'=' * 10} {title} {'=' * 10}")


def main():

    print_section("SAGE SANDBOX INTEGRATION TEST")

    # 1. Check original target.
    original_file = PROJECT_ROOT / TARGET_FILE

    print("Original target exists:", original_file.exists())

    # 2. Initialize sandbox.
    sandbox_manager = SandboxManager(
        str(SANDBOX_ROOT)
    )

    # 3. Initialize LLM.
    llm = OllamaClient()

    decision_engine = DecisionEngine(llm)

    # 4. Initialize sandbox-enabled orchestrator.
    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry_factory=create_sandbox_registry,
        sandbox_manager=sandbox_manager,
        project_root=str(PROJECT_ROOT)
    )

    # 5. Define objective.
    objective = f"""
    Create a new file at {TARGET_FILE}.

    Exact content:

    {CONTENT}

    Instructions:
    - Use create_file to create the file.
    - Do not use update_file.
    - Do not overwrite existing files.
    - list_files accepts directories only.
    - Do not pass a file path to list_files.
    - If a tool returns an error, read the error and choose
      a valid alternative action.
    - Do not claim success without tool confirmation.
    """

    # 6. Execute.
    result = orchestrator.start_task(objective)

    # 7. Execution status.
    print_section("EXECUTION RESULT")

    print("Status:", result.status)
    print("Iterations:", result.iteration_count)
    print("Result:", result.result)
    print("Error:", result.error)

    # 8. Sandbox information.
    workspace_path = result.context.get("sandbox_path")

    print_section("SANDBOX")

    print("Workspace:", workspace_path)

    # 9. Decisions.
    print_section("DECISION HISTORY")

    for decision in result.decisions:
        print(decision)

    # 10. Tool results.
    print_section("TOOL RESULTS")

    for tool_result in result.tool_results:
        print(tool_result)

    # 11. Recoverable tool errors.
    print_section("TOOL ERRORS")

    for error in result.context.get("tool_errors", []):
        print(error)

    # 12. Automatic validation.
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

    # 13. Change report.
    print_section("DETECTED CHANGES")

    changes = result.context.get("sandbox_changes", [])

    for change in changes:
        print(change)

    # 14. Diff preview.
    print_section("GENERATED DIFFS")

    diffs = result.context.get("sandbox_diffs", [])

    for item in diffs:

        print("\nFile:", item["path"])
        print("Status:", item["status"])
        print(item["diff"])

    # 15. Verify isolation.
    print_section("ISOLATION VERIFICATION")

    if workspace_path:

        sandbox_file = Path(workspace_path) / TARGET_FILE

        print("Sandbox file exists:", sandbox_file.exists())
        print("Original file exists:", original_file.exists())

        if sandbox_file.exists():

            actual_content = sandbox_file.read_text(
                encoding="utf-8"
            )

            print(
                "Content matches:",
                actual_content.strip() == CONTENT.strip()
            )

            print("\nActual content:")
            print(actual_content)

    else:
        print("No sandbox workspace was created.")


if __name__ == "__main__":
    main()
