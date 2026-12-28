
from pathlib import Path

from sage.core.approval import ApprovalManager
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.llm.ollama_client import OllamaClient
from sage.tools.filesystem import FilesystemTool
from sage.tools.registry import ToolRegistry


PROJECT_ROOT = r"D:\ai-agent"

TARGET_FILE = "data/llm_created_by_sage.txt"

CONTENT = """SAGE successfully created this file.
This file was generated through an LLM-driven tool call.
Human approval was required before writing.
"""


def main():

    print("\n===== SAGE LLM FILE MODIFICATION TEST =====")

    # 1. Initialize filesystem
    filesystem = FilesystemTool(PROJECT_ROOT)

    # 2. Initialize tool registry with permissions
    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=ApprovalManager()
    )

    # 3. Register filesystem tools
    registry.register(
        "list_files",
        "List files inside a project directory.",
        filesystem.list_files,
        permission="read"
    )

    registry.register(
        "read_file",
        "Read a non-sensitive project file.",
        filesystem.read_file,
        permission="read"
    )

    registry.register(
        "create_file",
        "Create a new file with the supplied content.",
        filesystem.create_file,
        permission="write"
    )

    registry.register(
        "update_file",
        "Replace the contents of an existing file.",
        filesystem.update_file,
        permission="write"
    )

    # 4. Initialize LLM and decision engine
    llm = OllamaClient()
    decision_engine = DecisionEngine(llm)

    # 5. Initialize orchestrator
    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry=registry
    )

    # 6. Define task
    objective = f"""
    Create a new file at {TARGET_FILE}.

    The file must contain exactly this content:

    {CONTENT}

    Instructions:
    - Use the create_file tool.
    - Do not use update_file.
    - Do not overwrite an existing file.
    - Do not claim success unless the tool confirms creation.
    """

    # 7. Execute task
    result = orchestrator.start_task(objective)

    # 8. Display execution status
    print("\n===== EXECUTION RESULT =====")

    print("Status:", result.status)
    print("Iterations:", result.iteration_count)
    print("Result:", result.result)
    print("Error:", result.error)

    # 9. Display decisions
    print("\n===== DECISION HISTORY =====")

    for decision in result.decisions:
        print(decision)

    # 10. Display tool results
    print("\n===== TOOL RESULTS =====")

    for tool_result in result.tool_results:
        print(tool_result)

    # 11. Verify actual file creation
    created_file = Path(PROJECT_ROOT) / TARGET_FILE

    print("\n===== FILE VERIFICATION =====")

    if created_file.exists():

        actual_content = created_file.read_text(
            encoding="utf-8"
        )

        print("File exists:", True)
        print("Content matches:", actual_content == CONTENT)
        print("\nActual content:")
        print(actual_content)

    else:
        print("File exists:", False)
        print("SAGE did not create the requested file.")


if __name__ == "__main__":
    main()
