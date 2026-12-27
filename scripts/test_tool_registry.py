from sage.tools.registry import ToolRegistry
from sage.tools.filesystem import FilesystemTool

registry = ToolRegistry()

filesystem = FilesystemTool(r"D:\ai-agent")

registry.register(
    name="list_files",
    description="Lists files inside the project",
    function=filesystem.list_files
)

print("AVAILABLE TOOLS:")
print(registry.list_tools())

print("\nEXECUTION RESULT:")
print(registry.execute("list_files", relative_path="."))