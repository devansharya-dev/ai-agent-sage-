
from sage.tools.filesystem import FilesystemTool
from sage.tools.registry import ToolRegistry
from sage.core.approval import ApprovalManager


PROJECT_ROOT = r"D:\ai-agent"

# Initialize components
filesystem = FilesystemTool(PROJECT_ROOT)
approval = ApprovalManager()

registry = ToolRegistry(
    allowed_permissions={"read", "write"},
    approval_manager=approval
)

# Register READ tools
registry.register(
    name="list_files",
    description="List project files and directories.",
    function=filesystem.list_files,
    permission="read"
)

registry.register(
    name="read_file",
    description="Read a project file.",
    function=filesystem.read_file,
    permission="read"
)

# Register WRITE tools
registry.register(
    name="create_file",
    description="Create a new project file.",
    function=filesystem.create_file,
    permission="write"
)

registry.register(
    name="update_file",
    description="Replace the content of an existing project file.",
    function=filesystem.update_file,
    permission="write"
)

# Display registered tools
print("\n========== REGISTERED TOOLS ==========")

for tool in registry.list_tools():
    print(tool)

# Test READ operation
print("\n========== READ TEST ==========")

result = registry.execute(
    "read_file",
    relative_path="data/test_sage.txt"
)

print("READ RESULT:")
print(result)

# Test CREATE operation
print("\n========== CREATE TEST ==========")

try:
    result = registry.execute(
        "create_file",
        relative_path="data/registry_created.txt",
        content="Created through SAGE Tool Registry."
    )

    print(result)

except (PermissionError, FileExistsError, OSError) as error:
    print("CREATE BLOCKED:", error)

# Test UPDATE operation
print("\n========== UPDATE TEST ==========")

try:
    result = registry.execute(
        "update_file",
        relative_path="data/test_sage.txt",
        content="Updated through SAGE Tool Registry."
    )

    print(result)

except (PermissionError, FileNotFoundError, OSError) as error:
    print("UPDATE BLOCKED:", error)

print("\n========== FINAL FILE CONTENT ==========")

print(filesystem.read_file("data/test_sage.txt"))
