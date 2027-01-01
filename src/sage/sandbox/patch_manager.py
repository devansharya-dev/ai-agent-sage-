import difflib
import hashlib
import os
import shutil
import tempfile
import uuid
from pathlib import Path


class PatchManager:
    EXCLUDED_DIRS = {
        ".git",
        "__pycache__",
        ".pytest_cache",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        ".next",
    }

    EXCLUDED_EXTENSIONS = {
        ".pem",
        ".key",
        ".p12",
        ".pfx",
    }

    MAX_FILE_SIZE = 1_000_000

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(65536), b""):
                digest.update(chunk)

        return digest.hexdigest()

    def _should_skip(self, path: Path) -> bool:
        name = path.name.lower()

        if path.is_symlink():
            return True

        if path.is_dir() and name in self.EXCLUDED_DIRS:
            return True

        if name == ".env" or (
            name.startswith(".env.") and name != ".env.example"
        ):
            return True

        if path.suffix.lower() in self.EXCLUDED_EXTENSIONS:
            return True

        return False

    def _collect_files(self, root: Path) -> dict:
        files = {}

        for path in root.rglob("*"):
            if self._should_skip(path):
                continue

            if not path.is_file():
                continue

            relative = path.relative_to(root)

            if any(
                part.lower() in self.EXCLUDED_DIRS
                for part in relative.parts
            ):
                continue

            resolved = path.resolve(strict=True)

            if not resolved.is_relative_to(root):
                raise PermissionError(
                    f"File outside project detected: {relative}"
                )

            if resolved.stat().st_size > self.MAX_FILE_SIZE:
                continue

            files[str(relative)] = resolved

        return files

    @staticmethod
    def _validate_relative_path(relative_path: str) -> Path:
        relative = Path(relative_path)

        if (
            not relative_path
            or relative.is_absolute()
            or ".." in relative.parts
            or not relative.parts
        ):
            raise PermissionError("Invalid relative file path.")

        if any(
            part.lower() in PatchManager.EXCLUDED_DIRS
            for part in relative.parts
        ):
            raise PermissionError("Excluded directory.")

        name = relative.name.lower()

        if name == ".env" or (
            name.startswith(".env.") and name != ".env.example"
        ):
            raise PermissionError("Sensitive file access blocked.")

        if relative.suffix.lower() in PatchManager.EXCLUDED_EXTENSIONS:
            raise PermissionError("Sensitive file access blocked.")

        return relative

    def _safe_file_path(
        self,
        root: Path,
        relative_path: str,
    ) -> Path:
        relative = self._validate_relative_path(relative_path)
        target = root / relative

        current = root

        for part in relative.parts:
            current = current / part

            if current.is_symlink():
                raise PermissionError(
                    f"Symbolic links are not allowed: {relative_path}"
                )

        resolved = target.resolve(strict=False)

        if not resolved.is_relative_to(root):
            raise PermissionError("Path escapes project directory.")

        if target.exists() and not target.is_file():
            raise ValueError("Expected a regular file.")

        return target

    def compare_projects(
        self,
        original_path: str,
        sandbox_path: str,
    ) -> list:
        original = Path(original_path).resolve(strict=True)
        sandbox = Path(sandbox_path).resolve(strict=True)

        if not original.is_dir() or not sandbox.is_dir():
            raise NotADirectoryError(
                "Original and sandbox paths must be directories."
            )

        if original == sandbox:
            raise ValueError(
                "Original and sandbox cannot be the same directory."
            )

        original_files = self._collect_files(original)
        sandbox_files = self._collect_files(sandbox)

        changes = []

        for relative_path in sorted(
            set(original_files) | set(sandbox_files)
        ):
            original_file = original_files.get(relative_path)
            sandbox_file = sandbox_files.get(relative_path)

            original_hash = (
                self._hash_file(original_file)
                if original_file else None
            )

            sandbox_hash = (
                self._hash_file(sandbox_file)
                if sandbox_file else None
            )

            if original_file is None:
                status = "added"

            elif sandbox_file is None:
                status = "deleted"

            elif original_hash != sandbox_hash:
                status = "modified"

            else:
                continue

            changes.append({
                "path": relative_path,
                "status": status,
                "original_hash": original_hash,
                "sandbox_hash": sandbox_hash,
            })

        return changes

    def generate_diff(
        self,
        original_path: str,
        sandbox_path: str,
        relative_path: str,
    ) -> str:
        original = Path(original_path).resolve(strict=True)
        sandbox = Path(sandbox_path).resolve(strict=True)

        if not original.is_dir() or not sandbox.is_dir():
            raise NotADirectoryError(
                "Original and sandbox paths must be directories."
            )

        original_file = self._safe_file_path(
            original,
            relative_path,
        )

        sandbox_file = self._safe_file_path(
            sandbox,
            relative_path,
        )

        if not original_file.exists() and not sandbox_file.exists():
            raise FileNotFoundError(relative_path)

        try:
            original_lines = (
                original_file.read_text(
                    encoding="utf-8"
                ).splitlines(keepends=True)
                if original_file.exists()
                else []
            )

            sandbox_lines = (
                sandbox_file.read_text(
                    encoding="utf-8"
                ).splitlines(keepends=True)
                if sandbox_file.exists()
                else []
            )

        except UnicodeDecodeError as error:
            raise ValueError(
                "Binary files cannot be displayed as text diffs."
            ) from error

        diff = difflib.unified_diff(
            original_lines,
            sandbox_lines,
            fromfile=f"original/{relative_path}",
            tofile=f"sandbox/{relative_path}",
        )

        return "".join(diff)

    @staticmethod
    def _atomic_write(target: Path, content: bytes):
        target.parent.mkdir(parents=True, exist_ok=True)

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=target.parent,
                delete=False,
            ) as temporary:
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
                temporary_path = Path(temporary.name)

            os.replace(temporary_path, target)

        finally:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()

    def apply_changes(
        self,
        original_path: str,
        sandbox_path: str,
        changes: list,
        approval_manager,
    ) -> dict:
        original = Path(original_path).resolve(strict=True)
        sandbox = Path(sandbox_path).resolve(strict=True)

        if not original.is_dir() or not sandbox.is_dir():
            raise NotADirectoryError(
                "Original and sandbox paths must be directories."
            )

        if original == sandbox:
            raise ValueError(
                "Original and sandbox cannot be the same."
            )

        if approval_manager is None:
            raise ValueError(
                "Human approval manager is required."
            )

        # Preflight: verify every source and destination before
        # asking for approval or modifying anything.
        operations = []

        for change in changes:
            relative_path = change["path"]
            status = change["status"]

            if status not in {"added", "modified", "deleted"}:
                raise ValueError(
                    f"Unsupported patch status: {status}"
                )

            original_file = self._safe_file_path(
                original,
                relative_path,
            )

            sandbox_file = self._safe_file_path(
                sandbox,
                relative_path,
            )

            expected_original_hash = change.get(
                "original_hash"
            )

            expected_sandbox_hash = change.get(
                "sandbox_hash"
            )

            if status == "added":
                if original_file.exists():
                    raise RuntimeError(
                        "Conflict: destination already exists: "
                        f"{relative_path}"
                    )

                if not sandbox_file.is_file():
                    raise RuntimeError(
                        f"Sandbox source missing: {relative_path}"
                    )

                if (
                    self._hash_file(sandbox_file)
                    != expected_sandbox_hash
                ):
                    raise RuntimeError(
                        "Sandbox changed after comparison: "
                        f"{relative_path}"
                    )

            elif status == "modified":
                if (
                    not original_file.is_file()
                    or not sandbox_file.is_file()
                ):
                    raise RuntimeError(
                        "Conflict: expected files missing: "
                        f"{relative_path}"
                    )

                if (
                    self._hash_file(original_file)
                    != expected_original_hash
                ):
                    raise RuntimeError(
                        "Original file changed after comparison: "
                        f"{relative_path}"
                    )

                if (
                    self._hash_file(sandbox_file)
                    != expected_sandbox_hash
                ):
                    raise RuntimeError(
                        "Sandbox changed after comparison: "
                        f"{relative_path}"
                    )

            elif status == "deleted":
                if (
                    not original_file.is_file()
                    or sandbox_file.exists()
                ):
                    raise RuntimeError(
                        "Conflict: unexpected file state: "
                        f"{relative_path}"
                    )

                if (
                    self._hash_file(original_file)
                    != expected_original_hash
                ):
                    raise RuntimeError(
                        "Original file changed after comparison: "
                        f"{relative_path}"
                    )

            operations.append({
                "path": relative_path,
                "status": status,
                "original_file": original_file,
                "sandbox_file": sandbox_file,
            })

        # Ask for approval for each individual file operation.
        approved = []

        for operation in operations:
            allowed = approval_manager.request_approval(
                tool_name="apply_patch",
                arguments={
                    "path": operation["path"],
                    "status": operation["status"],
                    "original_project": str(original),
                    "sandbox_project": str(sandbox),
                },
            )

            if allowed:
                approved.append(operation)

        if not approved:
            return {
                "success": True,
                "applied": [],
                "rejected": [
                    item["path"] for item in operations
                ],
                "backup_directory": None,
            }

        # Backups are stored outside the original project.
        backup_directory = (
            sandbox.parent
            / ".sage_backups"
            / uuid.uuid4().hex
        )

        if backup_directory.is_relative_to(original):
            raise PermissionError(
                "Backup directory must be outside the original project."
            )

        backup_directory.mkdir(
            parents=True,
            exist_ok=False,
        )

        applied = []

        try:
            for operation in approved:
                relative_path = operation["path"]
                status = operation["status"]

                original_file = operation["original_file"]
                sandbox_file = operation["sandbox_file"]

                backup_file = backup_directory / relative_path

                if status in {"modified", "deleted"}:
                    backup_file.parent.mkdir(
                        parents=True,
                        exist_ok=True,
                    )

                    shutil.copy2(
                        original_file,
                        backup_file,
                    )

                if status in {"added", "modified"}:
                    content = sandbox_file.read_bytes()

                    self._atomic_write(
                        original_file,
                        content,
                    )

                elif status == "deleted":
                    original_file.unlink()

                applied.append(operation)

        except Exception as error:
            rollback_errors = []

            for operation in reversed(applied):
                original_file = operation["original_file"]

                backup_file = (
                    backup_directory / operation["path"]
                )

                try:
                    if operation["status"] == "added":
                        if original_file.exists():
                            original_file.unlink()

                    elif operation["status"] in {
                        "modified",
                        "deleted",
                    }:
                        if backup_file.is_file():
                            self._atomic_write(
                                original_file,
                                backup_file.read_bytes(),
                            )

                except Exception as rollback_error:
                    rollback_errors.append(
                        f"{operation['path']}: {rollback_error}"
                    )

            raise RuntimeError(
                f"Patch application failed: {error}. "
                f"Rollback errors: {rollback_errors}. "
                f"Backups retained at: {backup_directory}"
            ) from error

        return {
            "success": True,
            "applied": [
                item["path"] for item in applied
            ],
            "rejected": [
                item["path"]
                for item in operations
                if item not in approved
            ],
            "backup_directory": str(backup_directory),
        }