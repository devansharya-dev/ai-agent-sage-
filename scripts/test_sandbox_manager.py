
from pathlib import Path

from sage.sandbox.manager import SandboxManager


PROJECT_ROOT = Path(r"D:\ai-agent")
SANDBOX_ROOT = Path(r"D:\sage-sandboxes")


def main():

    manager = SandboxManager(str(SANDBOX_ROOT))

    print("\n===== SANDBOX MANAGER TEST =====")

    workspace = manager.create_workspace(
        project_path=str(PROJECT_ROOT),
        task_id="sage_test_001"
    )

    print("\nWorkspace created:", workspace)

    print("\n===== SOURCE VERIFICATION =====")

    print("Original README exists:",
          (PROJECT_ROOT / "README.md").exists())

    print("Sandbox README exists:",
          (workspace / "README.md").exists())

    print("\n===== ISOLATION VERIFICATION =====")

    test_file = workspace / "sandbox_test.txt"
    test_file.write_text(
        "This file exists only inside the sandbox.",
        encoding="utf-8"
    )

    print("Sandbox file created:", test_file.exists())

    print(
        "Original file exists:",
        (PROJECT_ROOT / "sandbox_test.txt").exists()
    )

    print("\n===== CLEANUP =====")

    # Keep workspace for now; cleanup will be tested separately.
    print("Workspace retained for inspection:", workspace)


if __name__ == "__main__":
    main()
