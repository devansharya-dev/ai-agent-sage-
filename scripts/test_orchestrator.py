
from sage.llm.ollama_client import OllamaClient
from sage.core.planner import Planner
from sage.core.orchestrator import Orchestrator
from sage.tools.registry import ToolRegistry
from sage.tools.filesystem import FilesystemTool


llm = OllamaClient()
planner = Planner(llm)

registry = ToolRegistry()

filesystem = FilesystemTool(r"D:\ai-agent")

registry.register(
    name="list_files",
    description="Lists files and directories inside the project",
    function=filesystem.list_files
)

registry.register(
    name="read_file",
    description="Reads the contents of a project file",
    function=filesystem.read_file
)

orchestrator = Orchestrator(planner, registry)

state = orchestrator.start_task(
    "List the project files and read the README.md file"
)

print("\nSTATUS:", state.status)

print("\nCOMPLETED STEPS:")
for step in state.completed_steps:
    print("-", step)

print("\nEXECUTION RESULTS:")
for result in state.context.get("results", []):
    print(result)

print("\nERROR:", state.error)
