
from sage.codebase.parser import CodeParser

parser = CodeParser()

result = parser.parse_file(
    r"D:\ai-agent\src\sage\core\orchestrator.py"
)

print("\nFILE:", result["file"])

print("\nIMPORTS:")
for item in result["imports"]:
    print("-", item)

print("\nFUNCTIONS:")
for item in result["functions"]:
    print(item)

print("\nCLASSES:")
for item in result["classes"]:
    print(item)
