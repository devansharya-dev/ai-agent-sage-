
import ast
from pathlib import Path


class SandboxValidator:

    EXCLUDED_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
    }

    def __init__(self, max_file_size: int = 1_000_000):

        if max_file_size <= 0:
            raise ValueError("Maximum file size must be positive.")

        self.max_file_size = max_file_size

    def validate_workspace(self, workspace_path: str) -> dict:

        workspace = Path(workspace_path).resolve(strict=True)

        if not workspace.is_dir():
            raise NotADirectoryError(workspace)

        checked_files = []
        errors = []

        for file_path in workspace.rglob("*.py"):

            if any(
                part in self.EXCLUDED_DIRS
                for part in file_path.relative_to(workspace).parts
            ):
                continue

            if file_path.is_symlink():
                errors.append({
                    "file": str(file_path.relative_to(workspace)),
                    "error": "Symbolic links are not allowed."
                })
                continue

            try:

                resolved = file_path.resolve(strict=True)

                if not resolved.is_relative_to(workspace):
                    errors.append({
                        "file": str(file_path.relative_to(workspace)),
                        "error": "File is outside the workspace."
                    })
                    continue

                if not resolved.is_file():
                    continue

                if resolved.stat().st_size > self.max_file_size:
                    errors.append({
                        "file": str(file_path.relative_to(workspace)),
                        "error": "File exceeds maximum allowed size."
                    })
                    continue

                source = resolved.read_text(encoding="utf-8")

                ast.parse(
                    source,
                    filename=str(file_path)
                )

                checked_files.append(
                    str(file_path.relative_to(workspace))
                )

            except (SyntaxError, UnicodeDecodeError, OSError) as error:

                errors.append({
                    "file": str(file_path.relative_to(workspace)),
                    "error": str(error)
                })

        return {
            "valid": len(errors) == 0,
            "checked_files": checked_files,
            "checked_count": len(checked_files),
            "errors": errors,
            "error_count": len(errors)
        }
