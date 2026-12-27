
from sage.llm.ollama_client import OllamaClient
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.core.approval import ApprovalManager
from sage.tools.registry import ToolRegistry


execution_log = []


def simulated_write(content: str):
    execution_log.append(content)
    return f"Simulated write successful: {content}"


# Initialize LLM
llm = OllamaClient()

# Initialize Decision Engine
decision_engine = DecisionEngine(llm)

# Initialize Approval Manager
approval_manager = ApprovalManager()

# Initialize Tool Registry
registry = ToolRegistry(
    allowed_permissions={"read", "write"},
    approval_manager=approval_manager
)

# Register simulated write tool
registry.register(
    name="simulated_write",
    description="Perform a simulated write operation using the supplied content.",
    function=simulated_write,
    permission="write"
)

# Initialize Orchestrator
orchestrator = Orchestrator(
    decision_engine=decision_engine,
    registry=registry
)

# Execute task
state = orchestrator.start_task(
    "Use the simulated_write tool to write the message "
    "'Hello from SAGE autonomous agent'. "
    "Do not finish until the tool has been executed."
)

# Display results
print("\n========== SAGE END-TO-END TEST ==========")

print("STATUS:", state.status)
print("ITERATIONS:", state.iteration_count)

print("\nDECISIONS:")
for decision in state.decisions:
    print(decision)

print("\nEXECUTION LOG:")
print(execution_log)

print("\nTOOL RESULTS:")
print(state.tool_results)

print("\nFINAL RESULT:")
print(state.result)

print("\nERROR:")
print(state.error)
