
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from sage.llm.ollama_client import OllamaClient
from sage.core.decision_engine import DecisionEngine
from sage.core.orchestrator import Orchestrator
from sage.tools.registry import ToolRegistry
from sage.tools.filesystem import FilesystemTool
from sage.tools.code_search import CodeSearchTool


PROJECT_ROOT = r"D:\ai-agent"


# Initialize tools
filesystem = FilesystemTool(PROJECT_ROOT)
code_search = CodeSearchTool(PROJECT_ROOT)

# Initialize registry
registry = ToolRegistry()

registry.register(
    name="list_files",
    description="List files and directories in the project.",
    function=filesystem.list_files
)

registry.register(
    name="read_file",
    description="Read the contents of a project file.",
    function=filesystem.read_file
)

registry.register(
    name="search_text",
    description="Search for specific text inside project files.",
    function=code_search.search_text
)

registry.register(
    name="search_symbol",
    description="Find Python function, async function, or class definitions by name.",
    function=code_search.search_symbol
)


# Initialize LLM and decision engine
llm = OllamaClient()
decision_engine = DecisionEngine(llm)

# Initialize orchestrator
orchestrator = Orchestrator(
    decision_engine=decision_engine,
    registry=registry
)


# Execute task
state = orchestrator.start_task(
    "Find where the Orchestrator class is defined "
    "and locate the start_task function."
)


# Display results
print("\n========== SAGE EXECUTION ==========")

print("STATUS:", state.status)
print("ITERATIONS:", state.iteration_count)

print("\nDECISIONS:")
for decision in state.decisions:
    print(decision)

print("\nTOOL RESULTS:")
for result in state.tool_results:
    print(result)

print("\nFINAL RESULT:")
print(state.result)

print("\nERROR:")
print(state.error)
