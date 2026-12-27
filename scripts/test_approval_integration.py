
from sage.tools.registry import ToolRegistry
from sage.core.approval import ApprovalManager


def read_data():
    print("READ TOOL EXECUTED")
    return "Data read successfully."


def write_data():
    print("WRITE TOOL EXECUTED")
    return "Data written successfully."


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


print("\n--- READ TEST ---")
print(registry.execute("read_data"))

print("\n--- WRITE TEST ---")

try:
    result = registry.execute("write_data")
    print("RESULT:", result)

except PermissionError as error:
    print("BLOCKED:", error)

