
from sage.llm.ollama_client import OllamaClient
from sage.core.planner import Planner
from sage.core.orchestrator import Orchestrator

llm = OllamaClient()
planner = Planner(llm)

orchestrator = Orchestrator(planner)

state = orchestrator.start_task(
    "Understand a Python project"
)

print("Objective:", state.objective)
print("Status:", state.status)
print("Error:", state.error)
print("Plan:", state.context.get("plan"))
print("History:", state.execution_history)

