import inspect
import json
import time
import uuid
from pathlib import Path

from sage.core.state import AgentState
from sage.core.decision_engine import DecisionEngine
from sage.tools.registry import ToolRegistry
from sage.sandbox.validator import SandboxValidator
from sage.sandbox.patch_manager import PatchManager
from sage.evaluation.test_runner import TestRunner
from sage.evaluation.quality_checker import QualityChecker
from sage.evaluation.metrics import Metrics
from sage.agents.evaluator import Evaluator
from sage.sandbox.proposal_executor import ProposalExecutor


class Orchestrator:

    def __init__(
        self,
        decision_engine: DecisionEngine,
        registry: ToolRegistry = None,
        registry_factory=None,
        sandbox_manager=None,
        project_root: str = None,
        approval_manager=None,
        test_runner=None,
        quality_checker=None,
        metrics=None,
        evaluator=None,
        developer_agent=None,
        proposal_executor_factory=None,
    ):
        self.decision_engine = decision_engine
        self.registry = registry
        self.registry_factory = registry_factory
        self.sandbox_manager = sandbox_manager
        self.project_root = project_root
        self.approval_manager = approval_manager
        self.developer_agent = developer_agent
        self.proposal_executor_factory = (
            proposal_executor_factory or ProposalExecutor
        )

        sandbox_enabled = any([
            sandbox_manager is not None,
            registry_factory is not None,
            project_root is not None,
        ])

        if sandbox_enabled and not all([
            sandbox_manager,
            registry_factory,
            project_root,
        ]):
            raise ValueError(
                "Sandbox mode requires sandbox_manager, "
                "registry_factory and project_root."
            )

        if not sandbox_enabled and registry is None:
            raise ValueError("A registry is required.")

        if developer_agent is not None and not sandbox_enabled:
            raise ValueError(
                "DeveloperAgent mode requires sandbox mode. "
                "Configure sandbox_manager, registry_factory and project_root."
            )

        if developer_agent is not None and not callable(
            getattr(developer_agent, "generate_implementation", None)
        ):
            raise TypeError(
                "developer_agent must provide generate_implementation()."
            )

        if not callable(self.proposal_executor_factory):
            raise TypeError("proposal_executor_factory must be callable.")

        self.validator = SandboxValidator()
        self.patch_manager = PatchManager()
        self.test_runner = test_runner or TestRunner()
        self.quality_checker = quality_checker or QualityChecker()
        self.metrics = metrics or Metrics()
        self.evaluator = evaluator or Evaluator()

        self.max_consecutive_duplicates = 3

    # ---------------------------------------------------------
    # SANDBOX FINALIZATION
    # ---------------------------------------------------------

    def _finalize_sandbox(
        self,
        state: AgentState,
        approval_manager,
    ):

        evaluation_started = time.perf_counter()
        workspace = Path(state.context["sandbox_path"])

        # 1. Validate Python syntax and workspace structure.
        validation = self.validator.validate_workspace(
            str(workspace)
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
                details=validation["errors"],
            )
            return

        # 2. Run automated tests when a tests directory exists.
        tests_directory = workspace / "tests"

        if tests_directory.is_dir():
            print("\n===== AUTOMATED TESTING =====")

            test_result = self.test_runner.run_tests(
                workspace_path=str(workspace),
                test_path="tests",
            )

            state.context["test_results"] = test_result
            summary = test_result["summary"]

            print("Success:", test_result["success"])
            print("Skipped:", test_result.get("skipped", False))
            print("Total:", summary["total"])
            print("Passed:", summary["passed"])
            print("Failed:", summary["failed"])
            print("Skipped tests:", summary["skipped"])
            print("Errors:", summary.get("error", summary.get("errors", 0)))

            if test_result.get("skip_reason"):
                print("Skip reason:", test_result["skip_reason"])

            if test_result.get("timed_out"):
                print("Timeout:", test_result.get("error"))

            if test_result.get("stdout"):
                print("\nTEST OUTPUT:")
                print(test_result["stdout"])

            if test_result.get("stderr"):
                print("\nTEST ERRORS:")
                print(test_result["stderr"])

            state.add_history(
                action="sandbox_tests_completed",
                details={
                    "success": test_result["success"],
                    "skipped": test_result.get("skipped", False),
                    "summary": summary,
                },
            )

        else:
            test_result = {
                "success": None,
                "skipped": True,
                "skip_reason": "No tests directory found.",
                "summary": {
                    "total": 0,
                    "passed": 0,
                    "failed": 0,
                    "skipped": 0,
                    "error": 0,
                },
            }

            state.context["test_results"] = test_result
            print("\nNo tests directory found. Testing skipped.")

        # 3. Inspect code quality in the sandbox.
        print("\n===== CODE QUALITY INSPECTION =====")

        quality_result = self.quality_checker.inspect_project(
            str(workspace)
        )

        state.context["quality_results"] = quality_result
        quality_summary = quality_result["summary"]

        print("Success:", quality_result["success"])
        print("Files checked:", quality_summary["files_checked"])
        print("Files failed:", quality_summary["files_failed"])
        print("Errors:", quality_summary["errors"])
        print("Warnings:", quality_summary["warnings"])
        print("Info:", quality_summary["info"])

        # A missing tests directory is excluded from aggregate test metrics.
        metrics_test_result = (
            test_result
            if test_result["success"] is not None
            else None
        )

        evaluation_metrics = self.metrics.calculate(
            test_result=metrics_test_result,
            quality_result=quality_result,
            execution_time=time.perf_counter() - evaluation_started,
        )

        state.context["evaluation_metrics"] = evaluation_metrics

        state.add_history(
            action="sandbox_evaluation_completed",
            details=evaluation_metrics,
        )

        print("\n===== EVALUATION METRICS =====")
        print(evaluation_metrics)

        # 4. Run the Evaluator. TestRunner currently reports its error
        # count as 'error'; normalize it to the Evaluator's 'errors' key.
        normalized_test_results = dict(test_result)
        normalized_test_summary = dict(test_result["summary"])
        normalized_test_summary["errors"] = normalized_test_summary.get(
            "errors",
            normalized_test_summary.get("error", 0),
        )
        normalized_test_results["summary"] = normalized_test_summary

        evaluation_decision = self.evaluator.evaluate(
            test_results=normalized_test_results,
            quality_results=quality_result,
            metrics=evaluation_metrics,
        )

        state.context["evaluation_decision"] = evaluation_decision

        state.add_history(
            action="evaluator_decision_completed",
            details=evaluation_decision,
        )

        print("\n===== EVALUATOR DECISION =====")
        print("Decision:", evaluation_decision["decision"])
        print("Confidence:", evaluation_decision["confidence"])

        for reason in evaluation_decision["reasons"]:
            print("Reason:", reason)

        if evaluation_decision["recommendations"]:
            print("Recommendations:")
            for recommendation in evaluation_decision["recommendations"]:
                print("-", recommendation)

        # Only ACCEPT may proceed to diff generation and human approval.
        # REVIEW is a distinct status because evidence is insufficient.
        if evaluation_decision["decision"] != "ACCEPT":
            decision = evaluation_decision["decision"]

            if decision == "REVIEW":
                state.update_status("review_required")
                state.error = (
                    "Evaluator requires manual review. "
                    "Patch application blocked."
                )
            else:
                state.update_status("failed")
                state.error = (
                    f"Evaluator decision was {decision}. "
                    "Patch application blocked."
                )

            state.add_history(
                action="patch_application_blocked",
                details={
                    "evaluator_decision": decision,
                    "evaluation_reasons": evaluation_decision["reasons"],
                    "evaluation_evidence": evaluation_decision["evidence"],
                },
            )

            print(
                f"\nPATCH BLOCKED: Evaluator returned {decision}."
            )
            return

        # 5. Compare original project and sandbox.
        changes = self.patch_manager.compare_projects(
            self.project_root,
            str(workspace),
        )

        state.context["sandbox_changes"] = changes

        # 6. Generate diffs.
        diffs = []

        for change in changes:
            diff = self.patch_manager.generate_diff(
                self.project_root,
                str(workspace),
                change["path"],
            )

            diffs.append({
                "path": change["path"],
                "status": change["status"],
                "diff": diff,
            })

        state.context["sandbox_diffs"] = diffs

        print("\n===== SANDBOX CHANGE REPORT =====")
        print("Total changes:", len(changes))

        for change in changes:
            print(change["status"].upper(), change["path"])

        print("\n===== DIFF PREVIEW =====")

        for item in diffs:
            print(f"\n--- {item['path']} ---")
            print(item["diff"])

        # 7. Nothing to apply.
        if not changes:
            result = {
                "success": True,
                "applied": [],
                "rejected": [],
                "backup_directory": None,
            }

            state.context["patch_application"] = result

            state.add_history(
                action="patch_application_completed",
                details=result,
            )

            print("\nNo changes detected.")
            return

        # 8. Require human approval. Evaluator ACCEPT is not approval.
        if approval_manager is None:
            raise RuntimeError(
                "Patch application requires an ApprovalManager."
            )

        print("\n===== PATCH APPLICATION =====")
        print("Approval required for each changed file.")

        result = self.patch_manager.apply_changes(
            original_path=self.project_root,
            sandbox_path=str(workspace),
            changes=changes,
            approval_manager=approval_manager,
        )

        state.context["patch_application"] = result

        state.add_history(
            action="patch_application_completed",
            details=result,
        )

        print("\n===== PATCH APPLICATION RESULT =====")
        print("Success:", result["success"])
        print("Applied:", result["applied"])
        print("Rejected:", result["rejected"])
        print("Backup:", result["backup_directory"])

        # 9. Determine final task status.
        applied = result.get("applied", [])
        rejected = result.get("rejected", [])

        if not result.get("success", False):
            state.update_status("failed")
            state.error = (
                "Patch application did not complete successfully."
            )

            state.add_history(
                action="patch_application_failed",
                details=result,
            )

        elif rejected and not applied:
            state.update_status("approval_rejected")
            state.error = (
                "The sandbox work was completed, but the user "
                "rejected all changes to the original project."
            )

            state.add_history(
                action="patch_application_rejected",
                details={
                    "applied": applied,
                    "rejected": rejected,
                },
            )

            print(
                "\nTASK STATUS: APPROVAL REJECTED. "
                "Original project was not modified."
            )

        elif rejected and applied:
            state.update_status("partially_completed")
            state.error = (
                "Some sandbox changes were applied, but "
                "other changes were rejected by the user."
            )

            state.add_history(
                action="patch_application_partially_completed",
                details={
                    "applied": applied,
                    "rejected": rejected,
                },
            )

            print("\nTASK STATUS: PARTIALLY COMPLETED.")

        else:
            state.update_status("completed")

            state.add_history(
                action="patch_application_fully_completed",
                details={
                    "applied": applied,
                    "rejected": rejected,
                },
            )

            print(
                "\nTASK STATUS: COMPLETED. "
                "All approved changes were applied."
            )

    def _invoke_with_optional_state(self, method, state, **kwargs):
        """Call an agent method with AgentState when its signature supports it.

        This keeps compatibility with existing test doubles and integrations
        whose methods do not accept a ``state`` keyword argument.
        """
        try:
            parameters = inspect.signature(method).parameters
        except (TypeError, ValueError):
            return method(**kwargs)

        supports_state = (
            "state" in parameters
            or any(
                parameter.kind == inspect.Parameter.VAR_KEYWORD
                for parameter in parameters.values()
            )
        )

        if supports_state:
            kwargs["state"] = state

        return method(**kwargs)

    # ---------------------------------------------------------
    # DEVELOPER AGENT WORKFLOW
    # ---------------------------------------------------------

    def _run_developer_workflow(
        self,
        state: AgentState,
        approval_manager,
    ):
        """Run implementation, evaluation and bounded improvement in sandbox."""

        workspace = Path(state.context["sandbox_path"])

        state.current_step = "Build relevant project context"
        developer_context = self.decision_engine.build_developer_context(state)

        project_summary = developer_context["project_summary"]
        relevant_files = developer_context["relevant_files"]
        retrieval = developer_context["retrieval"]

        state.context["developer_context"] = {
            "project_summary": project_summary,
            "relevant_file_count": len(relevant_files),
            "retrieval": retrieval,
        }
        state.add_history(
            action="developer_context_built",
            details=state.context["developer_context"],
        )

        state.current_step = "Generate implementation proposal"
        proposal = self._invoke_with_optional_state(
            self.developer_agent.generate_implementation,
            state,
            objective=state.objective,
            project_context=project_summary,
            relevant_files=relevant_files,
        )
        state.increment_iteration()
        state.context["developer_proposal"] = proposal

        state.add_history(
            action="developer_proposal_generated",
            details={
                "status": proposal.get("status"),
                "summary": proposal.get("summary"),
                "change_count": len(proposal.get("changes", [])),
                "warnings": proposal.get("warnings", []),
                "attempt": state.iteration_count,
            },
        )

        if proposal["status"] == "needs_clarification":
            state.result = proposal.get(
                "summary",
                "DeveloperAgent needs clarification before implementation.",
            )
            state.update_status("needs_clarification")
            state.add_history(
                action="developer_clarification_required",
                details={
                    "summary": state.result,
                    "reasoning": proposal.get("reasoning", ""),
                },
            )
            return

        while True:
            state.current_step = "Apply implementation proposal inside sandbox"
            proposal_executor = self.proposal_executor_factory(str(workspace))
            execution_result = proposal_executor.execute(proposal)

            state.context["proposal_execution"] = execution_result
            state.add_history(
                action="developer_proposal_execution_completed",
                details={
                    "attempt": state.iteration_count,
                    "result": execution_result,
                },
            )

            if not execution_result.get("success", False):
                state.update_status("failed")
                state.error = execution_result.get(
                    "message",
                    "Developer proposal could not be applied to the sandbox.",
                )
                return

            state.result = proposal.get(
                "summary",
                "Implementation proposal applied to the sandbox.",
            )
            state.complete_step(
                f"Developer implementation attempt {state.iteration_count}"
            )
            state.update_status("completed")

            # Only ACCEPT can reach patch application inside this method.
            self._finalize_sandbox(state, approval_manager)

            evaluation = state.context.get("evaluation_decision")
            if not evaluation:
                return

            decision = evaluation.get("decision")
            if decision != "IMPROVE":
                return

            if state.iteration_count >= state.max_iterations:
                state.update_status("failed")
                state.error = (
                    "Maximum developer improvement attempts reached. "
                    "Unaccepted sandbox changes were not applied."
                )
                state.add_history(
                    action="developer_improvement_limit_reached",
                    details={
                        "attempts": state.iteration_count,
                        "max_iterations": state.max_iterations,
                        "evaluation_decision": evaluation,
                    },
                )
                return

            improve_method = getattr(
                self.developer_agent,
                "improve_implementation",
                None,
            )
            if not callable(improve_method):
                state.update_status("failed")
                state.error = (
                    "Evaluator requested improvement, but DeveloperAgent "
                    "does not provide improve_implementation(). "
                    "Sandbox changes were not applied."
                )
                state.add_history(
                    action="developer_improvement_unavailable",
                    details={"evaluation_decision": evaluation},
                )
                return

            # Refresh context to include the latest sandbox implementation.
            state.update_status("running")
            state.error = None
            state.current_step = "Refresh context for implementation improvement"
            refreshed_context = self.decision_engine.build_developer_context(
                state
            )

            state.context["developer_context"] = {
                "project_summary": refreshed_context["project_summary"],
                "relevant_file_count": len(
                    refreshed_context["relevant_files"]
                ),
                "retrieval": refreshed_context["retrieval"],
            }

            state.increment_iteration()
            state.current_step = "Generate improved implementation proposal"
            proposal = self._invoke_with_optional_state(
                improve_method,
                state,
                objective=state.objective,
                previous_proposal=proposal,
                test_results=state.context["test_results"],
                quality_results=state.context["quality_results"],
                project_context=refreshed_context["project_summary"],
                relevant_files=refreshed_context["relevant_files"],
            )

            state.context["developer_proposal"] = proposal
            state.add_history(
                action="developer_improvement_proposal_generated",
                details={
                    "attempt": state.iteration_count,
                    "status": proposal.get("status"),
                    "summary": proposal.get("summary"),
                    "change_count": len(proposal.get("changes", [])),
                    "warnings": proposal.get("warnings", []),
                    "previous_evaluation": evaluation,
                },
            )

            if proposal["status"] == "needs_clarification":
                state.result = proposal.get(
                    "summary",
                    "DeveloperAgent needs clarification to improve the implementation.",
                )
                state.update_status("needs_clarification")
                state.add_history(
                    action="developer_improvement_clarification_required",
                    details={
                        "summary": state.result,
                        "reasoning": proposal.get("reasoning", ""),
                    },
                )
                return

    # ---------------------------------------------------------
    # MAIN TASK EXECUTION
    # ---------------------------------------------------------

    def start_task(self, objective: str) -> AgentState:

        task_id = uuid.uuid4().hex

        state = AgentState(
            task_id=task_id,
            objective=objective,
        )

        state.update_status("running")

        executed_actions = set()
        consecutive_duplicates = 0

        try:

            # 1. Create isolated workspace.
            if self.sandbox_manager is not None:

                workspace = self.sandbox_manager.create_workspace(
                    project_path=self.project_root,
                    task_id=task_id,
                )

                state.context["sandbox_path"] = str(workspace)

                # 2. Bind tools to sandbox.
                active_registry = self.registry_factory(
                    str(workspace)
                )

            else:

                active_registry = self.registry

            active_approval_manager = (
                self.approval_manager
                or getattr(
                    active_registry,
                    "approval_manager",
                    None,
                )
            )

            available_tools = active_registry.list_tools()

            state.context["available_tools"] = available_tools
            state.context["blocked_actions"] = []
            state.context["tool_errors"] = []
            state.context["decision_feedback"] = None

            # DeveloperAgent is an alternate implementation path. The legacy
            # dynamic tool loop remains unchanged when it is not configured.
            if self.developer_agent is not None:
                self._run_developer_workflow(
                    state,
                    active_approval_manager,
                )
                return state

            # 3. Dynamic decision loop.
            while state.iteration_count < state.max_iterations:

                decision = self.decision_engine.decide(
                    state,
                    available_tools,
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
                    json.dumps(arguments, sort_keys=True),
                )

                # 4. Block repeated calls.
                if action_key in executed_actions:

                    consecutive_duplicates += 1

                    blocked = {
                        "tool": tool_name,
                        "arguments": arguments,
                        "reason": (
                            "This exact tool call was already attempted. "
                            "Choose a different action using the "
                            "previous tool results."
                        ),
                    }

                    state.context["blocked_actions"].append(blocked)

                    feedback = {
                        "type": "duplicate_action",
                        "message": (
                            "Your previous tool call was blocked because "
                            "the exact same tool and arguments were "
                            "already executed or attempted."
                        ),
                        "blocked_tool": tool_name,
                        "blocked_arguments": arguments,
                        "consecutive_duplicates": consecutive_duplicates,
                        "instruction": (
                            "Do not repeat this call. Review the previous "
                            "tool results. If the objective is not yet "
                            "satisfied, choose a different useful tool "
                            "call. If it is satisfied, use FINISH."
                        ),
                    }

                    state.context["decision_feedback"] = feedback

                    state.context["tool_errors"].append({
                        "success": False,
                        "tool": tool_name,
                        "arguments": arguments,
                        "error": feedback["message"],
                    })

                    state.add_history(
                        action="duplicate_action_blocked",
                        details=blocked,
                    )

                    print("\nDUPLICATE ACTION BLOCKED:", blocked)

                    print(
                        "Consecutive duplicate attempts:",
                        consecutive_duplicates,
                    )

                    if (
                        consecutive_duplicates
                        >= self.max_consecutive_duplicates
                    ):

                        state.update_status("failed")

                        state.error = (
                            "Repeated duplicate tool calls detected. "
                            "The LLM could not recover after "
                            f"{consecutive_duplicates} attempts."
                        )

                        state.add_history(
                            action="repeated_duplicate_actions",
                            details=feedback,
                        )

                        print(
                            "\nTASK STOPPED: LLM repeatedly selected "
                            "the same blocked action."
                        )

                        break

                    continue

                # New action selected.
                consecutive_duplicates = 0

                state.context["decision_feedback"] = None
                state.current_step = decision["description"]

                executed_actions.add(action_key)

                try:

                    active_registry.validate(
                        tool_name,
                        arguments,
                    )

                    result = active_registry.execute(
                        tool_name,
                        **arguments,
                    )

                    state.record_tool_result(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=result,
                    )

                    state.complete_step(
                        decision["description"],
                    )

                    state.context["decision_feedback"] = {
                        "type": "tool_success",
                        "tool": tool_name,
                        "arguments": arguments,
                        "result": result,
                        "instruction": (
                            "Review this result before deciding "
                            "your next action. Do not repeat the "
                            "same successful tool call."
                        ),
                    }

                except PermissionError:
                    raise

                except Exception as tool_error:

                    error_result = {
                        "success": False,
                        "error": str(tool_error),
                    }

                    state.record_tool_result(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=error_result,
                    )

                    state.context["tool_errors"].append(
                        error_result
                    )

                    state.context["decision_feedback"] = {
                        "type": "tool_error",
                        "tool": tool_name,
                        "arguments": arguments,
                        "error": str(tool_error),
                        "instruction": (
                            "The tool call failed. Understand the error "
                            "and choose a corrected action. Do not "
                            "repeat the same arguments without a reason."
                        ),
                    }

                    state.add_history(
                        action="tool_execution_failed",
                        details={
                            "tool": tool_name,
                            "arguments": arguments,
                            "error": str(tool_error),
                        },
                    )

                    print(
                        "\nTOOL ERROR - RETURNING FEEDBACK TO LLM:",
                        str(tool_error),
                    )

                    continue

            else:

                state.update_status("max_iterations_reached")
                state.error = "Maximum iteration limit reached."

            # 5. Validate, test and apply sandbox changes.
            if (
                state.status == "completed"
                and self.sandbox_manager is not None
            ):

                self._finalize_sandbox(
                    state,
                    active_approval_manager,
                )

        except Exception as error:

            state.update_status("failed")
            state.error = str(error)

            state.add_history(
                action="execution_failed",
                details=str(error),
            )

            print("\nORCHESTRATOR ERROR:", str(error))

        return state
