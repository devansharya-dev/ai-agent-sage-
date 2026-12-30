
from sage.tools.registry import ToolRegistry


class MockApprovalManager:

    def __init__(self, approved=True):
        self.approved = approved
        self.requests = []

    def request_approval(self, tool_name, arguments):

        self.requests.append({
            "tool": tool_name,
            "arguments": arguments
        })

        return self.approved


def create_registry(approval_manager=None):

    execution_log = []

    def read_data():
        execution_log.append("read")
        return "Data read successfully."

    def write_data():
        execution_log.append("write")
        return "Data written successfully."

    registry = ToolRegistry(
        allowed_permissions={"read"},
        approval_manager=approval_manager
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

    return registry, execution_log


def test_read_permission():

    registry, execution_log = create_registry()

    result = registry.execute("read_data")

    assert result == "Data read successfully."
    assert execution_log == ["read"]


def test_write_without_permission():

    approval = MockApprovalManager(approved=True)

    registry, execution_log = create_registry(approval)

    try:
        registry.execute("write_data")
    except PermissionError:
        pass
    else:
        raise AssertionError("Expected permission denial.")

    assert execution_log == []
    assert approval.requests == []


def test_write_after_permission_and_approval():

    approval = MockApprovalManager(approved=True)

    registry, execution_log = create_registry(approval)

    registry.grant_permission("write")

    result = registry.execute("write_data")

    assert result == "Data written successfully."
    assert execution_log == ["write"]
    assert len(approval.requests) == 1


def test_write_rejected_by_approval():

    approval = MockApprovalManager(approved=False)

    registry, execution_log = create_registry(approval)

    registry.grant_permission("write")

    try:
        registry.execute("write_data")
    except PermissionError:
        pass
    else:
        raise AssertionError("Expected approval rejection.")

    assert execution_log == []
    assert len(approval.requests) == 1
