
import json

from sage.codebase.context import CodebaseContext


def main():

    project_root = r"D:\ai-agent"

    context_builder = CodebaseContext(project_root)

    context = context_builder.build()

    print("\n========== PROJECT SUMMARY ==========")

    print(json.dumps(
        context["project"],
        indent=2,
    ))

    print("\n========== ANALYSIS SUMMARY ==========")

    print(json.dumps(
        context["analysis"],
        indent=2,
    ))

    print("\n========== DEPENDENCIES ==========")

    for category, modules in context["dependencies"].items():

        print(f"\n{category.upper()} ({len(modules)}):")

        for module in modules:
            print("-", module)

    print("\n========== SAMPLE FILE CONTEXT ==========")

    sample_file = "src\\sage\\core\\orchestrator.py"

    if sample_file in context["files"]:

        print(json.dumps(
            context["files"][sample_file],
            indent=2,
        ))

    else:
        print("Sample file was not found in analyzed context.")

    print("\n========== ERRORS ==========")

    print(json.dumps(
        context["errors"],
        indent=2,
    ))

    print("\nCODEBASE CONTEXT BUILD COMPLETED")


if __name__ == "__main__":
    main()
