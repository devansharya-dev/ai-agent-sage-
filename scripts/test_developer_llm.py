
import json

from sage.agents.developer import DeveloperAgent
from sage.llm.ollama_client import OllamaClient


def main():
    print("===== SAGE DEVELOPER AGENT TEST =====")

    llm = OllamaClient(
        model="qwen2.5-coder:7b"
    )

    developer = DeveloperAgent(llm)

    objective = """
Create a Python calculator module.

Requirements:
1. Implement add(a, b).
2. Implement subtract(a, b).
3. Implement multiply(a, b).
4. Implement divide(a, b).
5. Raise ZeroDivisionError when dividing by zero.
6. Use clear function names and basic type hints.
"""

    print("\nGenerating implementation proposal...")

    proposal = developer.generate_implementation(
        objective=objective,
        project_context={
            "project_type": "Python",
            "language": "Python 3.10",
        },
        relevant_files=[],
    )

    print("\n===== DEVELOPER PROPOSAL =====")
    print(json.dumps(proposal, indent=2))

    print("\n===== RESULT =====")
    print("Status:", proposal["status"])
    print("Changes:", len(proposal["changes"]))

    for change in proposal["changes"]:
        print("\nFile:", change["path"])
        print("Action:", change["action"])
        print("Content:")
        print(change["content"])


if __name__ == "__main__":
    main()
