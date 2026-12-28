
from pathlib import Path

from sage.sandbox.manager import SandboxManager
from sage.sandbox.patch_manager import PatchManager


ORIGINAL = Path(r"D:\ai-agent")
SANDBOX_ROOT = Path(r"D:\sage-sandboxes")
TASK_ID = "sage_patch_test_002"


def main():

    print("\n===== PATCH MANAGER TEST =====")

    # Create a fresh snapshot of the original project.
    sandbox_manager = SandboxManager(str(SANDBOX_ROOT))

    workspace = sandbox_manager.create_workspace(
        project_path=str(ORIGINAL),
        task_id=TASK_ID
    )

    print("Fresh workspace:", workspace)

    # Modify an existing file only inside the sandbox.
    readme = workspace / "README.md"

    original_content = readme.read_text(encoding="utf-8")

    readme.write_text(
        original_content + "\n<!-- Sandbox test modification -->\n",
        encoding="utf-8"
    )

    # Create a new file inside the sandbox.
    new_file = workspace / "sandbox_new_file.py"

    new_file.write_text(
        'print("Created inside the sandbox.")\n',
        encoding="utf-8"
    )

    # Compare original and sandbox.
    patch_manager = PatchManager()

    changes = patch_manager.compare_projects(
        str(ORIGINAL),
        str(workspace)
    )

    print("\n===== DETECTED CHANGES =====")

    for change in changes:
        print(change)

    # Display README diff.
    print("\n===== MODIFIED FILE DIFF =====")

    diff = patch_manager.generate_diff(
        str(ORIGINAL),
        str(workspace),
        "README.md"
    )

    print(diff)

    # Display new file diff.
    print("\n===== NEW FILE DIFF =====")

    new_diff = patch_manager.generate_diff(
        str(ORIGINAL),
        str(workspace),
        "sandbox_new_file.py"
    )

    print(new_diff)

    # Verify original project is untouched.
    print("\n===== ORIGINAL VERIFICATION =====")

    print(
        "README unchanged:",
        readme.read_text(encoding="utf-8")
        != (ORIGINAL / "README.md").read_text(encoding="utf-8")
    )

    print(
        "New file exists in original:",
        (ORIGINAL / "sandbox_new_file.py").exists()
    )


if __name__ == "__main__":
    main()
