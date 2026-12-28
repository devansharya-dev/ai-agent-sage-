
import json
import uuid

from sage.core.state import AgentState
from sage.core.decision_engine import DecisionEngine
from sage.tools.registry import ToolRegistry
from sage.sandbox.validator import SandboxValidator
from sage.sandbox.patch_manager import PatchManager


class Orchestrator:

    def __init__(
        self,
        decision_engine: DecisionEngine,
        registry: ToolRegistry = None,
        registry_factory=None,
        sandbox_manager=None,
        project_root: str = None
    ):

        self.decision_engine = decision_engine
        self.registry = registry
        self.registry_factory = registry_factory
        self.sandbox_manager = sandbox_manager
        self.project_root = project_root

        sandbox_enabled = any([
            sandbox_manager is not None,
            registry_factory is not None,
            project_root is not None
        ])

        if sandbox_enabled and not all([
            sandbox_manager,
            registry_factory,
            project_root
        ]):
            raise ValueError(
                "Sandbox mode requires sandbox_manager, "
                "registry_factory and project_root."
            )

        if not sandbox_enabled and registry is None:
            raise ValueError("A registry is required.")

        self.validator = SandboxValidator()
        self.patch_manager = PatchManager()

    def _finalize_sandbox(self, state: AgentState):

        workspace = state.context["sandbox_path"]

        # 1. Validate sandbox files.
        validation = self.validator.validate_workspace(
            workspace
        )

        state.context["sandbox_validation"] = validation

        print("\n===== SANDBOX VALIDATION =====")
        print("Valid:", validation["valid"])
        print("Files checked:", validation["checked_count"])
        print("Errors:", validation["error_count"])

        if not validation["valid"]:

            state.update_status("failed")
            state.error = "Sandbox validation failed."

            state.add_history(
                action="sandbox_validation_failed",
                details=validation["errors"]
            )

            return

        # 2. Compare original and sandbox.
        changes = self.patch_manager.compare_projects(
            self.project_root,
            workspace
        )

        state.context["sandbox_changes"] = changes

        # 3. Generate diffs.
        diffs = []

        for change in changes:

            diff = self.patch_manager.generate_diff(
                self.project_root,
                workspace,
                change["path"]
            )

            diffs.append({
                "path": change["path"],
                "status": change["status"],
                "diff": diff
            })

        state.context["sandbox_diffs"] = diffs

        print("\n===== SANDBOX CHANGE REPORT =====")
        print("Total changes:", len(changes))

        for change in changes:
            print(
                change["status"].upper(),
                change["path"]
            )

        print("\n===== DIFF PREVIEW =====")

        for item in diffs:
            print(f"\n--- {item['path']} ---")
            print(item["diff"])

    def start_task(self, objective: str) -> AgentState:

        task_id = uuid.uuid4().hex

        state = AgentState(
            task_id=task_id,
            objective=objective
        )

        state.update_status("running")

        executed_actions = set()

        try:

            # 1. Create isolated workspace.
            if self.sandbox_manager is not None:

                workspace = self.sandbox_manager.create_workspace(
                    project_path=self.project_root,
                    task_id=task_id
                )

                state.context["sandbox_path"] = str(workspace)

                # 2. Create tools bound to the sandbox.
                active_registry = self.registry_factory(
                    str(workspace)
                )

            else:
                active_registry = self.registry

            available_tools = active_registry.list_tools()

            state.context["available_tools"] = available_tools
            state.context["blocked_actions"] = []
            state.context["tool_errors"] = []

            # 3. Dynamic decision loop.
            while state.iteration_count < state.max_iterations:

                decision = self.decision_engine.decide(
                    state,
                    available_tools
                )

                state.increment_iteration()
                state.record_decision(decision)

                if decision["action"] == "FINISH":

                    state.result = decision["result"]
                    state.update_status("completed")
                    break

                tool_name = decision["tool"]
                arguments = decision["arguments"]

                action_key = (
                    tool_name,
                    json.dumps(arguments, sort_keys=True)
                )

                # 4. Block repeated calls.
                if action_key in executed_actions:

                    blocked = {
                        "tool": tool_name,
                        "arguments": arguments,
                        "reason": "This exact tool call was already attempted."
                    }

                    state.context["blocked_actions"].append(blocked)

                    state.add_history(
                        action="duplicate_action_blocked",
                        details=blocked
                    )

                    print("\nDUPLICATE ACTION BLOCKED:", blocked)
                    continue

                state.current_step = decision["description"]

                # Record attempted calls to prevent infinite retries.
                executed_actions.add(action_key)

                try:

                    # 5. Validate and execute.
                    active_registry.validate(
                        tool_name,
                        arguments
                    )

                    result = active_registry.execute(
                        tool_name,
                        **arguments
                    )

                    state.record_tool_result(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=result
                    )

                    state.complete_step(
                        decision["description"]
                    )

                except PermissionError:
                    # Never allow the LLM to bypass a permission decision.
                    raise

                except Exception as tool_error:

                    # 6. Give recoverable tool errors back to the LLM.
                    error_result = {
                        "success": False,
                        "error": str(tool_error)
                    }

                    state.record_tool_result(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=error_result
                    )

                    state.context["tool_errors"].append(
                        error_result
                    )

                    state.add_history(
                        action="tool_execution_failed",
                        details={
                            "tool": tool_name,
                            "arguments": arguments,
                            "error": str(tool_error)
                        }
                    )

                    print(
                        "\nTOOL ERROR — RETURNING FEEDBACK TO LLM:",
                        str(tool_error)
                    )

                    continue

            else:

                state.update_status("max_iterations_reached")
                state.error = "Maximum iteration limit reached."

            # 7. Validate and generate diffs after successful completion.
            if (
                state.status == "completed"
                and self.sandbox_manager is not None
            ):
                self._finalize_sandbox(state)

        except Exception as error:

            state.update_status("failed")
            state.error = str(error)

            state.add_history(
                action="execution_failed",
                details=str(error)
            )

        return state
