
from pathlib import Path

from sage.sandbox.validator import SandboxValidator


WORKSPACE = Path(r"D:\sage-sandboxes\sage_test_001")


def main():

    validator = SandboxValidator()

    print("\n===== SANDBOX VALIDATOR TEST =====")

    # Test 1: Validate existing Python files
    result = validator.validate_workspace(str(WORKSPACE))

    print("\n===== VALIDATION RESULT =====")
    print("Valid:", result["valid"])
    print("Files checked:", result["checked_count"])
    print("Errors:", result["error_count"])

    print("\n===== CHECKED FILES =====")

    for file in result["checked_files"]:
        print(file)

    # Test 2: Introduce a temporary syntax error
    invalid_file = WORKSPACE / "invalid_test.py"

    try:
        invalid_file.write_text(
            "def broken_function(\n    print('broken')\n",
            encoding="utf-8"
        )

        invalid_result = validator.validate_workspace(
            str(WORKSPACE)
        )

        print("\n===== INVALID SYNTAX TEST =====")
        print("Valid:", invalid_result["valid"])
        print("Errors:", invalid_result["error_count"])

        for error in invalid_result["errors"]:
            print(error)

    finally:
        if invalid_file.exists():
            invalid_file.unlink()

    print("\nTemporary invalid file removed.")


if __name__ == "__main__":
    main()
