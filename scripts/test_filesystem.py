
from sage.tools.filesystem import FilesystemTool

tool = FilesystemTool(r"D:\ai-agent")

print("\n--- PROJECT FILES ---")
print(tool.list_files())

print("\n--- README CONTENT ---")
print(tool.read_file("README.md")[:500])

print("\n--- PROJECT STRUCTURE ---")
for item in tool.get_project_structure():
    print(item)
