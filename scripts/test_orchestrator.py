
from sage.llm.ollama_client import OllamaClient
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.core.state import AgentState
from sage.tools.registry import ToolRegistry
from sage.tools.filesystem import FilesystemTool


# Initialize LLM
llm = OllamaClient()

# Initialize Decision Engine
decision_engine = DecisionEngine(llm)

# Initialize Registry
registry = ToolRegistry()

# Initialize Filesystem
filesystem = FilesystemTool(r"D:\ai-agent")

# Register tools
registry.register(
    name="list_files",
    description="Lists project files and directories",
    function=filesystem.list_files
)

registry.register(
    name="read_file",
    description="Reads a project file",
    function=filesystem.read_file
)

# Initialize Orchestrator
orchestrator = Orchestrator(
    decision_engine=decision_engine,
    registry=registry
)

# Start task
state = orchestrator.start_task(
    "List the project files and read the README.md file. "
    "Then summarize what the README contains."
)

# Display results
print("\nSTATUS:", state.status)

print("\nITERATIONS:", state.iteration_count)

print("\nDECISIONS:")
for decision in state.decisions:
    print(decision)

print("\nCOMPLETED STEPS:")
for step in state.completed_steps:
    print("-", step)

print("\nTOOL RESULTS:")
for result in state.tool_results:
    print(result)

print("\nFINAL RESULT:", state.result)

print("\nERROR:", state.error)
