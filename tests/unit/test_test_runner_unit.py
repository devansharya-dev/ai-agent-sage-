
from pathlib import Path

import pytest

from sage.evaluation.test_runner import TestRunner


@pytest.fixture
def runner():
    return TestRunner(default_timeout=10)


@pytest.fixture
def workspace(tmp_path):
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    return tmp_path


def write_test(workspace, filename, content):
    test_file = workspace / "tests" / filename
    test_file.write_text(content, encoding="utf-8")
    return test_file


def test_runner_initialization():
    runner = TestRunner(default_timeout=30)

    assert runner.default_timeout == 30


def test_runner_rejects_invalid_timeout():
    with pytest.raises(ValueError):
        TestRunner(default_timeout=0)


def test_runner_executes_passing_tests(runner, workspace):
    write_test(
        workspace,
        "test_sample.py",
        """
def test_addition():
    assert 2 + 2 == 4


def test_string():
    assert "sage".upper() == "SAGE"
""",
    )

    result = runner.run_tests(str(workspace))

    assert result["success"] is True
    assert result["skipped"] is False
    assert result["summary"]["total"] == 2
    assert result["summary"]["passed"] == 2
    assert result["summary"]["failed"] == 0


def test_runner_detects_failing_tests(runner, workspace):
    write_test(
        workspace,
        "test_failure.py",
        """
def test_failure():
    assert 2 + 2 == 5
""",
    )

    result = runner.run_tests(str(workspace))

    assert result["success"] is False
    assert result["skipped"] is False
    assert result["summary"]["total"] == 1
    assert result["summary"]["failed"] == 1


def test_runner_detects_no_tests(runner, workspace):
    (workspace / "tests" / "notes.txt").write_text(
        "No test cases here.",
        encoding="utf-8",
    )

    result = runner.run_tests(str(workspace))

    assert result["success"] is True
    assert result["skipped"] is True
    assert result["summary"]["total"] == 0
    assert result["skip_reason"] == "No tests were collected."


def test_runner_rejects_path_traversal(runner, workspace):
    with pytest.raises(PermissionError):
        runner.run_tests(
            str(workspace),
            test_path="../outside",
        )


def test_runner_rejects_non_python_test_file(runner, workspace):
    file_path = workspace / "tests" / "notes.txt"
    file_path.write_text("Not Python.", encoding="utf-8")

    with pytest.raises(ValueError):
        runner.run_tests(
            str(workspace),
            test_path="tests/notes.txt",
        )


def test_runner_removes_generated_report(runner, workspace):
    write_test(
        workspace,
        "test_cleanup.py",
        """
def test_example():
    assert True
""",
    )

    runner.run_tests(str(workspace))

    assert not (workspace / ".sage_pytest_report.xml").exists()
