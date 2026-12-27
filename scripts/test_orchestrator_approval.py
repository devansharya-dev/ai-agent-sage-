
from sage.core.orchestrator import Orchestrator
from sage.core.approval import ApprovalManager
from sage.tools.registry import ToolRegistry


# Track whether the tool actually executed
execution_log = []


def simulated_write(content: str):
    execution_log.append(content)
    return f"Simulated write completed: {content}"


# Deterministic decision engine for integration testing
class TestDecisionEngine:

    def __init__(self):
        self.step = 0

    def decide(self, state, available_tools):

        if self.step == 0:
            self.step += 1

            return {
                "action": "USE_TOOL",
                "tool": "simulated_write",
                "arguments": {
                    "content": "Hello from SAGE"
                },
                "description": "Perform simulated write"
            }

        return {
            "action": "FINISH",
            "result": "Task completed successfully."
        }


# Configure approval and permissions
approval_manager = ApprovalManager()

registry = ToolRegistry(
    allowed_permissions={"read", "write"},
    approval_manager=approval_manager
)

registry.register(
    name="simulated_write",
    description="Perform a safe simulated write operation.",
    function=simulated_write,
    permission="write"
)


# Initialize orchestrator
orchestrator = Orchestrator(
    decision_engine=TestDecisionEngine(),
    registry=registry
)


# Run task
state = orchestrator.start_task(
    "Perform a safe simulated write operation."
)


# Display results
print("\n========== ORCHESTRATOR APPROVAL TEST ==========")

print("STATUS:", state.status)
print("ITERATIONS:", state.iteration_count)

print("\nTOOL EXECUTION LOG:")
print(execution_log)

print("\nTOOL RESULTS:")
print(state.tool_results)

print("\nFINAL RESULT:")
print(state.result)

print("\nERROR:")
print(state.error)

