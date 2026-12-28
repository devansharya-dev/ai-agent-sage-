
from sage.tools.filesystem import FilesystemTool


filesystem = FilesystemTool(r"D:\ai-agent")

result = filesystem.create_file(
    relative_path="data/test_sage.txt",
    content="Hello! SAGE created this file successfully."
)

print(result)

print("\nFILE CONTENT:")
print(filesystem.read_file("data/test_sage.txt"))
