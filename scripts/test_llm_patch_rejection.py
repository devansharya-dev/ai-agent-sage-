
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

TARGET_FILE = f"data/sage_rejection_test_{uuid.uuid4().hex[:8]}.txt"

CONTENT = (
    "SAGE created this file inside its sandbox.\n"
    "Patch application was rejected."
)


class ScriptedApprovalManager(ApprovalManager):

    def __init__(self):
        self.responses = [True, False]
        self.approval_history = []

    def request_approval(self, tool_name: str, arguments: dict) -> bool:

        if not self.responses:
            raise RuntimeError(
                "Unexpected additional approval request."
            )

        approved = self.responses.pop(0)

        self.approval_history.append({
            "tool": tool_name,
            "arguments": arguments,
            "approved": approved,
        })

        print("\n========== SCRIPTED APPROVAL ==========")
        print("Tool:", tool_name)
        print("Arguments:", arguments)
        print("Decision:", "APPROVED" if approved else "REJECTED")

        return approved


def create_sandbox_registry(
    workspace_path: str,
    approval_manager,
):

    filesystem = FilesystemTool(workspace_path)

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=approval_manager,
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


def main():

    print("\n========== SAGE PATCH REJECTION TEST ==========")

    original_file = PROJECT_ROOT / TARGET_FILE

    if original_file.exists():
        raise RuntimeError(
            "Generated target unexpectedly exists."
        )

    approval_manager = ScriptedApprovalManager()

    sandbox_manager = SandboxManager(
        str(SANDBOX_ROOT)
    )

    llm = OllamaClient()
    decision_engine = DecisionEngine(llm)

    orchestrator = Orchestrator(
        decision_engine=decision_engine,
        registry_factory=lambda workspace: create_sandbox_registry(
            workspace,
            approval_manager,
        ),
        sandbox_manager=sandbox_manager,
        project_root=str(PROJECT_ROOT),
        approval_manager=approval_manager,
    )

    objective = f"""
    Create a new file at {TARGET_FILE}.

    Exact content:

    {CONTENT}

    Instructions:
    - Use create_file.
    - Do not use update_file.
    - Do not overwrite existing files.
    - Do not claim success without tool confirmation.
    """

    result = orchestrator.start_task(objective)

    workspace_path = result.context.get("sandbox_path")

    if not workspace_path:
        raise AssertionError(
            "Sandbox workspace was not created."
        )

    sandbox_file = Path(workspace_path) / TARGET_FILE

    patch_result = result.context.get("patch_application")

    print("\n========== EXECUTION RESULT ==========")
    print("Status:", result.status)
    print("Result:", result.result)
    print("Error:", result.error)

    print("\n========== APPROVAL HISTORY ==========")

    for approval in approval_manager.approval_history:
        print(approval)

    print("\n========== PATCH RESULT ==========")
    print(patch_result)

    print("\n========== ISOLATION VERIFICATION ==========")

    print("Sandbox file exists:", sandbox_file.exists())
    print("Original file exists:", original_file.exists())

    # Verify the first approval was for sandbox file creation.
    assert len(approval_manager.approval_history) == 2, (
        "Expected exactly two approval requests."
    )

    first_approval = approval_manager.approval_history[0]
    second_approval = approval_manager.approval_history[1]

    assert first_approval["tool"] == "create_file"
    assert first_approval["approved"] is True

    assert second_approval["tool"] == "apply_patch"
    assert second_approval["approved"] is False

    # Sandbox creation must have succeeded.
    assert sandbox_file.is_file(), (
        "Expected file to exist in sandbox."
    )

    assert sandbox_file.read_text(
        encoding="utf-8"
    ) == CONTENT

    # The original project must remain untouched.
    assert not original_file.exists(), (
        "SAFETY FAILURE: Rejected patch modified original project."
    )

    # Patch must report rejection, not application.
    assert patch_result is not None

    assert patch_result["applied"] == [], (
        "Rejected patch unexpectedly contains applied files."
    )

    assert TARGET_FILE.replace("/", "\\") in [
        path.replace("/", "\\")
        for path in patch_result["rejected"]
    ], "Expected target file to appear in rejected patches."

    print("\n< PASS > Sandbox file was created.")
    print("< PASS > Patch approval was rejected.")
    print("< PASS > No file was applied to the original project.")
    print("< PASS > Original project remains untouched.")

    print("\n========== REJECTION TEST PASSED ==========")


if __name__ == "__main__":
    main()
