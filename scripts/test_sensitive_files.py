
from sage.tools.filesystem import FilesystemTool


filesystem = FilesystemTool(r"D:\ai-agent")

test_files = [
    ".env",
    ".env.local",
    ".env.production",
    ".env.example",
    "private.key",
    "config.py"
]

for filename in test_files:

    result = filesystem._is_sensitive_file(
        filesystem.root / filename
    )

    print(f"{filename}: {'BLOCKED' if result else 'ALLOWED'}")
