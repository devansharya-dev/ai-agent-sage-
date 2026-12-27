
from sage.llm.ollama_client import OllamaClient
from sage.core.decision_engine import DecisionEngine
from sage.core.state import AgentState
from sage.tools.registry import ToolRegistry
from sage.tools.filesystem import FilesystemTool


# Initialize LLM
llm = OllamaClient()

# Initialize Decision Engine
decision_engine = DecisionEngine(llm)

# Initialize Registry
registry = ToolRegistry()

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

# Create Agent State
state = AgentState(
    task_id="task_001",
    objective="Understand the project structure"
)

# Get available tools
available_tools = registry.list_tools()

# Ask Decision Engine
decision = decision_engine.decide(
    state,
    available_tools
)

# Display result
print("\nAGENT DECISION:")
print(decision)
