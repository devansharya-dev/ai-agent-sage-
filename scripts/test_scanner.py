
from sage.codebase.scanner import CodebaseScanner

scanner = CodebaseScanner(r"D:\ai-agent")

result = scanner.scan()

print("\nPROJECT ROOT:")
print(result["project_root"])

print("\nTOTAL FILES:")
print(result["total_files"])

print("\nTOTAL DIRECTORIES:")
print(result["total_directories"])

print("\nLANGUAGES:")
print(result["languages"])

print("\nIMPORTANT FILES:")
for file in result["important_files"]:
    print("-", file)
