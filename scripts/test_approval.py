
from sage.core.approval import ApprovalManager


def test_approval_granted(monkeypatch):

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "y"
    )

    approval = ApprovalManager()

    result = approval.request_approval(
        tool_name="write_file",
        arguments={
            "file_path": "auth.py",
            "content": "Updated authentication logic"
        }
    )

    assert result is True


def test_approval_rejected(monkeypatch):

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "n"
    )

    approval = ApprovalManager()

    result = approval.request_approval(
        tool_name="write_file",
        arguments={
            "file_path": "auth.py",
            "content": "Updated authentication logic"
        }
    )

    assert result is False
