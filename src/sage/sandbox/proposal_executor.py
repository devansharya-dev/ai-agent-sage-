
from pathlib import Path, PurePosixPath, PureWindowsPath
from collections.abc import Mapping

from sage.tools.filesystem import FilesystemTool


class ProposalExecutor:

    def __init__(self, workspace_path: str):

        self.workspace = Path(workspace_path).resolve()

        if not self.workspace.exists() or not self.workspace.is_dir():
            raise ValueError("Invalid sandbox workspace.")

        self.filesystem = FilesystemTool(str(self.workspace))

    def _validate_path(self, relative_path: str) -> Path:

        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError("File path must be a non-empty string.")

        if "\x00" in relative_path:
            raise ValueError("Null bytes are not allowed in file paths.")

        windows_path = PureWindowsPath(relative_path)
        posix_path = PurePosixPath(relative_path)

        if windows_path.is_absolute() or windows_path.drive:
            raise PermissionError("Absolute paths are forbidden.")

        if posix_path.is_absolute():
            raise PermissionError("Absolute paths are forbidden.")

        if ".." in posix_path.parts or ".." in windows_path.parts:
            raise PermissionError("Path traversal is forbidden.")

        if any(":" in part for part in posix_path.parts):
            raise PermissionError("Invalid path component.")

        target = self.workspace.joinpath(*posix_path.parts)

        current = self.workspace

        for part in posix_path.parts:
            current = current / part

            if current.is_symlink():
                raise PermissionError(
                    f"Symbolic links are not allowed: {relative_path}"
                )

        resolved_target = target.resolve(strict=False)

        if not resolved_target.is_relative_to(self.workspace):
            raise PermissionError(
                "Access outside sandbox workspace is forbidden."
            )

        return resolved_target

    def _validate_proposal(self, proposal: Mapping) -> list:

        if not isinstance(proposal, Mapping):
            raise TypeError("Proposal must be a mapping.")

        if proposal.get("status") != "success":
            raise ValueError("Proposal status must be success.")

        changes = proposal.get("changes")

        if not isinstance(changes, list):
            raise ValueError("Proposal changes must be a list.")

        if not changes:
            raise ValueError("Proposal contains no changes.")

        validated = []
        seen_paths = set()

        for change in changes:

            if not isinstance(change, Mapping):
                raise TypeError("Each change must be a mapping.")

            required = {"path", "action", "content", "reason"}

            if not required.issubset(change):
                raise ValueError("Change is missing required fields.")

            relative_path = change["path"]
            action = change["action"]
            content = change["content"]
            reason = change["reason"]

            target = self._validate_path(relative_path)

            if action not in {"create", "update"}:
                raise ValueError(f"Unsupported action: {action}")

            if not isinstance(content, str):
                raise TypeError("Change content must be a string.")

            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("Change reason must be non-empty.")

            # Reject sensitive files before any write begins.
            if self.filesystem._is_sensitive_file(target):
                raise PermissionError(
                    f"Sensitive file access is forbidden: {relative_path}"
                )

            normalized_path = target.relative_to(
                self.workspace
            ).as_posix().casefold()

            if normalized_path in seen_paths:
                raise ValueError(
                    f"Duplicate change path: {relative_path}"
                )

            seen_paths.add(normalized_path)

            if action == "create":

                if target.exists():
                    raise FileExistsError(
                        f"Cannot create existing file: {relative_path}"
                    )

                if not target.parent.is_dir():
                    raise FileNotFoundError(
                        f"Parent directory does not exist: {target.parent}"
                    )

            else:

                if not target.exists():
                    raise FileNotFoundError(
                        f"Cannot update missing file: {relative_path}"
                    )

                if not target.is_file():
                    raise IsADirectoryError(relative_path)

            validated.append({
                "path": relative_path,
                "action": action,
                "content": content,
                "reason": reason,
                "target": target,
            })

        return validated

    def _rollback(self, snapshots: list) -> list:

        rollback_errors = []

        for snapshot in reversed(snapshots):

            target = snapshot["target"]

            try:

                if snapshot["existed"]:
                    target.write_bytes(snapshot["content"])

                elif target.exists():
                    target.unlink()

            except Exception as exc:
                rollback_errors.append(
                    f"{target}: {exc}"
                )

        return rollback_errors

    def execute(self, proposal: Mapping) -> dict:

        if not isinstance(proposal, Mapping):
            raise TypeError("Proposal must be a mapping.")

        if proposal.get("status") == "needs_clarification":
            return {
                "success": False,
                "status": "needs_clarification",
                "applied": [],
                "message": proposal.get(
                    "summary",
                    "DeveloperAgent needs clarification."
                ),
            }

        # Validate all changes before writing anything.
        changes = self._validate_proposal(proposal)

        # Capture original state for rollback.
        snapshots = []

        for change in changes:

            target = change["target"]
            existed = target.exists()

            snapshots.append({
                "target": target,
                "existed": existed,
                "content": target.read_bytes() if existed else None,
            })

        applied = []

        try:

            for change in changes:

                # Revalidate immediately before each write.
                target = self._validate_path(change["path"])

                if self.filesystem._is_sensitive_file(target):
                    raise PermissionError(
                        f"Sensitive file access is forbidden: "
                        f"{change['path']}"
                    )

                if change["action"] == "create":

                    result = self.filesystem.create_file(
                        relative_path=change["path"],
                        content=change["content"],
                    )

                else:

                    result = self.filesystem.update_file(
                        relative_path=change["path"],
                        content=change["content"],
                    )

                applied.append({
                    "path": change["path"],
                    "action": change["action"],
                    "result": result,
                })

        except Exception as exc:

            rollback_errors = self._rollback(snapshots)

            if rollback_errors:
                raise RuntimeError(
                    "Execution failed and rollback was incomplete. "
                    f"Original error: {exc}. "
                    f"Rollback errors: {rollback_errors}"
                ) from exc

            raise RuntimeError(
                f"Proposal execution failed. Changes were rolled back: {exc}"
            ) from exc

        return {
            "success": True,
            "status": "applied",
            "workspace": str(self.workspace),
            "applied": applied,
            "message": (
                f"Successfully applied {len(applied)} "
                "change(s) inside the sandbox."
            ),
        }
