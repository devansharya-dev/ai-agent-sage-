
from pathlib import Path

from sage.sandbox.executor import SandboxExecutor


WORKSPACE = Path(r"D:\sage-sandboxes\sage_test_001")


def main():

    executor = SandboxExecutor(default_timeout=10)

    print("\n===== SANDBOX EXECUTOR TEST =====")

    script = WORKSPACE / "sandbox_hello.py"

    script.write_text(
        'print("Hello from SAGE Sandbox!")\n'
        'print("Execution successful.")\n',
        encoding="utf-8"
    )

    print("\nRunning Python script...")

    result = executor.execute_python(
        workspace_path=str(WORKSPACE),
        relative_path="sandbox_hello.py"
    )

    print("\n===== EXECUTION RESULT =====")
    print("Success:", result["success"])
    print("Return code:", result["returncode"])
    print("Timed out:", result["timed_out"])

    print("\n===== STDOUT =====")
    print(result["stdout"])

    print("\n===== STDERR =====")
    print(result["stderr"])

    print("\n===== PATH SECURITY TEST =====")

    try:
        executor.execute_python(
            workspace_path=str(WORKSPACE),
            relative_path="../outside.py"
        )

    except PermissionError as error:
        print("Path traversal blocked:", error)


if __name__ == "__main__":
    main()
