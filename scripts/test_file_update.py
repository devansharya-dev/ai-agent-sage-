
from sage.tools.filesystem import FilesystemTool


filesystem = FilesystemTool(r"D:\ai-agent")

result = filesystem.update_file(
    relative_path="data/test_sage.txt",
    content="Hello SAGE! I can now modify existing files."
)

print(result)

print("\nUPDATED FILE CONTENT:")
print(filesystem.read_file("data/test_sage.txt"))
