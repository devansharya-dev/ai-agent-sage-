
from sage.llm.ollama_client import OllamaClient
from sage.core.planner import Planner

llm = OllamaClient()
planner = Planner(llm)

plan = planner.create_plan(
    "Understand a Python project"
)

for step in plan:
    print(f"{step['step_id']}. {step['description']}")

