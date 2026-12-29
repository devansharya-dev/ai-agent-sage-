
import tempfile
from pathlib import Path

from sage.evaluation.test_runner import TestRunner


def create_test_project(root: Path):
    tests_dir = root / "tests"
    tests_dir.mkdir()

    (tests_dir / "test_sample.py").write_text(
        """
def test_addition():
    assert 2 + 2 == 4


def test_string():
    assert "sage".upper() == "SAGE"
""",
        encoding="utf-8",
    )

    return tests_dir


def test_passing_tests():
    print("\nTEST 1: Passing pytest cases")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        create_test_project(root)

        runner = TestRunner()

        result = runner.run_tests(
            workspace_path=str(root),
        )

        print("Summary:", result["summary"])

        assert result["success"] is True
        assert result["summary"]["total"] == 2
        assert result["summary"]["passed"] == 2
        assert result["summary"]["failed"] == 0

        print("PASS: Both tests passed.")


def test_failing_tests():
    print("\nTEST 2: Failing pytest case")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        tests_dir = create_test_project(root)

        (tests_dir / "test_failure.py").write_text(
            """
def test_failure():
    assert 2 + 2 == 5
""",
            encoding="utf-8",
        )

        runner = TestRunner()

        result = runner.run_tests(
            workspace_path=str(root),
        )

        print("Summary:", result["summary"])

        assert result["success"] is False
        assert result["summary"]["failed"] == 1

        print("PASS: Failure correctly detected.")


def test_timeout():
    print("\nTEST 3: Timeout handling")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        tests_dir = root / "tests"
        tests_dir.mkdir()

        (tests_dir / "test_slow.py").write_text(
            """
import time

def test_slow():
    time.sleep(5)
""",
            encoding="utf-8",
        )

        runner = TestRunner(default_timeout=1)

        result = runner.run_tests(
            workspace_path=str(root),
        )

        print("Timed out:", result["timed_out"])

        assert result["success"] is False
        assert result["timed_out"] is True

        print("PASS: Timeout correctly detected.")


def test_path_traversal():
    print("\nTEST 4: Path traversal protection")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        runner = TestRunner()

        try:
            runner.run_tests(
                workspace_path=str(root),
                test_path="../outside",
            )

        except PermissionError:
            print("PASS: Path traversal blocked.")

        else:
            raise AssertionError(
                "Path traversal was not blocked."
            )


if __name__ == "__main__":
    test_passing_tests()
    test_failing_tests()
    test_timeout()
    test_path_traversal()

    print("\nALL TEST RUNNER TESTS PASSED.")
