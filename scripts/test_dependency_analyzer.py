
from sage.codebase.dependency_analyzer import DependencyAnalyzer


analyzer = DependencyAnalyzer(r"D:\ai-agent")

result = analyzer.analyze_project()

print("\nPROJECT ROOT:")
print(result["project_root"])

print("\nANALYZED FILES:")
print(result["analyzed_files"])

for category, modules in result["dependencies"].items():

    print(f"\n{category.upper()}:")

    for module in modules:
        print("-", module)
