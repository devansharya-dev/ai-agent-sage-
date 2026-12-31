
from pathlib import Path

import pytest

from sage.sandbox.proposal_executor import ProposalExecutor


@pytest.fixture
def workspace(tmp_path):
    return tmp_path


@pytest.fixture
def executor(workspace):
    return ProposalExecutor(workspace)


def make_proposal(*changes, status="success"):
    return {
        "status": status,
        "summary": "Test implementation",
        "reasoning": "Unit test proposal",
        "changes": list(changes),
        "tests": [],
        "warnings": [],
    }


def make_change(path, action="create", content="print('hello')"):
    return {
        "path": path,
        "action": action,
        "content": content,
        "reason": "Unit test change",
    }


def test_create_file_success(executor, workspace):
    proposal = make_proposal(
        make_change("calculator.py", content="def add(a, b):\n    return a + b\n")
    )

    result = executor.execute(proposal)
    target = workspace / "calculator.py"

    assert result["success"] is True
    assert target.exists()
    assert target.read_text(encoding="utf-8") == (
        "def add(a, b):\n    return a + b\n"
    )


def test_update_existing_file_success(executor, workspace):
    target = workspace / "calculator.py"
    target.write_text("OLD CONTENT", encoding="utf-8")

    proposal = make_proposal(
        make_change("calculator.py", "update", "NEW CONTENT")
    )

    result = executor.execute(proposal)

    assert result["success"] is True
    assert target.read_text(encoding="utf-8") == "NEW CONTENT"


def test_duplicate_paths_are_rejected(executor, workspace):
    proposal = make_proposal(
        make_change("calculator.py"),
        make_change("calculator.py", content="duplicate"),
    )

    with pytest.raises(ValueError):
        executor.execute(proposal)

    assert not (workspace / "calculator.py").exists()


def test_parent_directory_traversal_is_rejected(executor, workspace):
    proposal = make_proposal(make_change("../outside.py"))

    with pytest.raises(PermissionError):
        executor.execute(proposal)

    assert not (workspace.parent / "outside.py").exists()


@pytest.mark.parametrize(
    "sensitive_path",
    [
        ".env",
        ".env.local",
        "config.pem",
        "private.key",
        "certificate.p12",
        "backup.pfx",
    ],
)
def test_sensitive_files_are_rejected(executor, sensitive_path):
    proposal = make_proposal(make_change(sensitive_path))

    with pytest.raises(PermissionError):
        executor.execute(proposal)


def test_existing_file_create_is_rejected_before_any_write(
    executor, workspace
):
    existing_file = workspace / "existing.py"
    existing_file.write_text("ORIGINAL", encoding="utf-8")

    proposal = make_proposal(
        make_change("new_file.py"),
        make_change("existing.py"),
    )

    with pytest.raises(FileExistsError):
        executor.execute(proposal)

    assert existing_file.read_text(encoding="utf-8") == "ORIGINAL"
    assert not (workspace / "new_file.py").exists()


def test_update_missing_file_is_rejected(executor, workspace):
    proposal = make_proposal(
        make_change("missing.py", "update", "updated")
    )

    with pytest.raises(FileNotFoundError):
        executor.execute(proposal)

    assert not (workspace / "missing.py").exists()


def test_needs_clarification_does_not_write_files(executor, workspace):
    proposal = make_proposal(status="needs_clarification")

    result = executor.execute(proposal)

    assert result["success"] is False
    assert result["status"] == "needs_clarification"
    assert list(workspace.iterdir()) == []


def test_mid_execution_failure_rolls_back_created_files(
    executor, workspace, monkeypatch
):
    first_file = workspace / "first.py"
    second_file = workspace / "second.py"

    original_open = Path.open

    def failing_open(path, mode="r", *args, **kwargs):
        if path == second_file and mode in ("x", "w"):
            raise OSError("Simulated write failure")

        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)

    proposal = make_proposal(
        make_change("first.py", content="first"),
        make_change("second.py", content="second"),
    )

    with pytest.raises(RuntimeError, match="rolled back"):
        executor.execute(proposal)

    assert not first_file.exists()
    assert not second_file.exists()


def test_mid_execution_failure_restores_updated_file(
    executor, workspace, monkeypatch
):
    first_file = workspace / "first.py"
    second_file = workspace / "second.py"

    first_file.write_text("ORIGINAL CONTENT", encoding="utf-8")

    original_open = Path.open

    def failing_open(path, mode="r", *args, **kwargs):
        if path == second_file and mode in ("x", "w"):
            raise OSError("Simulated write failure")

        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)

    proposal = make_proposal(
        make_change(
            "first.py",
            action="update",
            content="MODIFIED CONTENT",
        ),
        make_change("second.py", content="new file"),
    )

    with pytest.raises(RuntimeError, match="rolled back"):
        executor.execute(proposal)

    assert first_file.read_text(encoding="utf-8") == "ORIGINAL CONTENT"
    assert not second_file.exists()
