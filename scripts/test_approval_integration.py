
from sage.tools.registry import ToolRegistry
from sage.core.approval import ApprovalManager


def test_read_and_approved_write(monkeypatch):

    execution_log = []

    def read_data():
        execution_log.append("read")
        return "Data read successfully."

    def write_data():
        execution_log.append("write")
        return "Data written successfully."

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "y"
    )

    approval = ApprovalManager()

    registry = ToolRegistry(
        allowed_permissions={"read", "write"},
        approval_manager=approval
    )

    registry.register(
        name="read_data",
        description="Read data",
        function=read_data,
        permission="read"
    )

    registry.register(
        name="write_data",
        description="Write data",
        function=write_data,
        permission="write"
    )

    read_result = registry.execute("read_data")

    assert read_result == "Data read successfully."
    assert execution_log == ["read"]

    write_result = registry.execute("write_data")

    assert write_result == "Data written successfully."
    assert execution_log == ["read", "write"]
