
import inspect
import json
from pathlib import PurePosixPath, PureWindowsPath
from collections.abc import Mapping

from sage.llm.ollama_client import OllamaClient
from sage.llm.prompts import DeveloperPrompts


class DeveloperAgent:

    ALLOWED_ACTIONS = {"create", "update"}
    VALID_STATUSES = {"success", "needs_clarification"}

    def __init__(self, llm: OllamaClient):
        if llm is None or not callable(getattr(llm, "generate", None)):
            raise TypeError("A valid OllamaClient is required.")

        self.llm = llm
        self.prompts = DeveloperPrompts()

    def _generate(self, prompt: str, state=None) -> str:
        """
        Generate an LLM response.

        Pass AgentState when the LLM supports it.
        Preserve compatibility with existing fake LLM clients.
        """
        generate = self.llm.generate

        try:
            parameters = inspect.signature(generate).parameters
        except (TypeError, ValueError):
            return generate(prompt)

        supports_state = (
            "state" in parameters
            or any(
                parameter.kind == inspect.Parameter.VAR_KEYWORD
                for parameter in parameters.values()
            )
        )

        if state is not None and supports_state:
            return generate(prompt, state=state)

        return generate(prompt)

    def _parse_response(self, response: str) -> dict:

        if not isinstance(response, str) or not response.strip():
            raise ValueError("LLM returned an empty response.")

        response = response.strip()

        if response.startswith("```"):
            lines = response.splitlines()

            if len(lines) < 3:
                raise ValueError("Incomplete Markdown code fence.")

            response = "\n".join(lines[1:-1]).strip()

        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                "Developer Agent returned invalid JSON."
            ) from error

        if not isinstance(result, dict):
            raise ValueError("Developer response must be a JSON object.")

        return result

    def _validate_path(self, file_path: str) -> str:

        if not isinstance(file_path, str) or not file_path.strip():
            raise ValueError("File path must be a non-empty string.")

        if "\x00" in file_path:
            raise ValueError("Invalid file path.")

        posix_path = PurePosixPath(file_path)
        windows_path = PureWindowsPath(file_path)

        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or windows_path.drive
            or ".." in posix_path.parts
            or ".." in windows_path.parts
        ):
            raise ValueError(
                f"Unsafe project-relative path: {file_path}"
            )

        if file_path in {".", ""}:
            raise ValueError("A file path is required.")

        return file_path

    def _validate_change(self, change: dict) -> dict:

        if not isinstance(change, Mapping):
            raise ValueError("Every change must be a dictionary.")

        required_fields = {
            "path",
            "action",
            "content",
            "reason",
        }

        missing = required_fields - set(change)

        if missing:
            raise ValueError(
                f"Change is missing required fields: {sorted(missing)}"
            )

        path = self._validate_path(change["path"])

        action = change["action"]

        if action not in self.ALLOWED_ACTIONS:
            raise ValueError(f"Unsupported file action: {action}")

        if not isinstance(change["content"], str):
            raise ValueError("File content must be a string.")

        if not isinstance(change["reason"], str) or not change["reason"].strip():
            raise ValueError("Change reason must be a non-empty string.")

        return {
            "path": path,
            "action": action,
            "content": change["content"],
            "reason": change["reason"],
        }

    def _validate_proposal(self, proposal: dict) -> dict:

        status = proposal.get("status")

        if status not in self.VALID_STATUSES:
            raise ValueError(f"Invalid proposal status: {status}")

        summary = proposal.get("summary")

        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Proposal summary is required.")

        reasoning = proposal.get("reasoning")

        if not isinstance(reasoning, str):
            raise ValueError("Proposal reasoning must be a string.")

        changes = proposal.get("changes", [])
        tests = proposal.get("tests", [])
        warnings = proposal.get("warnings", [])

        if not isinstance(changes, list):
            raise ValueError("Changes must be a list.")

        if not isinstance(tests, list):
            raise ValueError("Tests must be a list.")

        if not isinstance(warnings, list):
            raise ValueError("Warnings must be a list.")

        if status == "needs_clarification" and changes:
            raise ValueError(
                "Clarification proposals cannot contain file changes."
            )

        validated_changes = [
            self._validate_change(change)
            for change in changes
        ]

        paths = [change["path"] for change in validated_changes]

        if len(paths) != len(set(paths)):
            raise ValueError("Duplicate file paths in proposal.")

        for test in tests:
            if not isinstance(test, Mapping):
                raise ValueError("Every test description must be a dictionary.")

        if not all(isinstance(warning, str) for warning in warnings):
            raise ValueError("Every warning must be a string.")

        return {
            "status": status,
            "summary": summary,
            "reasoning": reasoning,
            "changes": validated_changes,
            "tests": tests,
            "warnings": warnings,
        }

    def generate_implementation(
        self,
        objective: str,
        project_context: dict | None = None,
        relevant_files: list | None = None,
        state=None,
    ) -> dict:

        prompt = self.prompts.build_implementation_prompt(
            objective=objective,
            project_context=project_context,
            relevant_files=relevant_files,
        )

        response = self._generate(prompt, state)

        proposal = self._parse_response(response)

        return self._validate_proposal(proposal)

    def improve_implementation(
        self,
        objective: str,
        previous_proposal: dict,
        test_results: dict,
        quality_results: dict,
        project_context: dict | None = None,
        relevant_files: list | None = None,
        state=None,
    ) -> dict:
        """
        Generate a corrected implementation using evaluation feedback.
        The returned proposal is validated before use.
        """

        prompt = self.prompts.build_improvement_prompt(
            objective=objective,
            previous_proposal=previous_proposal,
            test_results=test_results,
            quality_results=quality_results,
            project_context=project_context,
            relevant_files=relevant_files,
        )

        response = self._generate(prompt, state)

        proposal = self._parse_response(response)

        return self._validate_proposal(proposal)

    def review_code(
        self,
        objective: str,
        code: str,
        file_path: str,
        state=None,
    ) -> dict:

        safe_path = self._validate_path(file_path)

        prompt = self.prompts.build_code_review_prompt(
            objective=objective,
            code=code,
            file_path=safe_path,
        )

        response = self._generate(prompt, state)

        result = self._parse_response(response)

        if result.get("status") != "success":
            raise ValueError("Code review did not complete successfully.")

        if not isinstance(result.get("issues"), list):
            raise ValueError("Code review issues must be a list.")

        if not isinstance(result.get("summary"), str):
            raise ValueError("Code review summary must be a string.")

        return result
