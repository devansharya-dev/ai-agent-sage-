
import subprocess
import sys
from pathlib import Path


class SandboxExecutor:

    def __init__(self, default_timeout: int = 30):

        if default_timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.default_timeout = default_timeout

    def _validate_workspace(self, workspace_path: str) -> Path:

        workspace = Path(workspace_path).resolve(strict=True)

        if not workspace.is_dir():
            raise NotADirectoryError(workspace)

        return workspace

    def _resolve_script(
        self,
        workspace: Path,
        relative_path: str
    ) -> Path:

        relative = Path(relative_path)

        if relative.is_absolute() or ".." in relative.parts:
            raise PermissionError(
                "Script path must stay inside the workspace."
            )

        current = workspace

        for part in relative.parts:
            current = current / part

            if current.is_symlink():
                raise PermissionError(
                    "Symbolic links are not allowed."
                )

        script = current.resolve(strict=True)

        if not script.is_relative_to(workspace):
            raise PermissionError(
                "Script is outside the workspace."
            )

        if not script.is_file():
            raise FileNotFoundError(relative_path)

        if script.suffix.lower() != ".py":
            raise ValueError("Only Python files can be executed.")

        return script

    def execute_python(
        self,
        workspace_path: str,
        relative_path: str,
        timeout: int = None
    ) -> dict:

        workspace = self._validate_workspace(workspace_path)

        script = self._resolve_script(
            workspace,
            relative_path
        )

        execution_timeout = (
            timeout if timeout is not None else self.default_timeout
        )

        if execution_timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        try:

            process = subprocess.run(
                [sys.executable, str(script)],
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=execution_timeout,
                shell=False
            )

            return {
                "success": process.returncode == 0,
                "returncode": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "timed_out": False
            }

        except subprocess.TimeoutExpired as error:

            stdout = error.stdout or ""
            stderr = error.stderr or ""

            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")

            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")

            return {
                "success": False,
                "returncode": None,
                "stdout": stdout,
                "stderr": stderr,
                "timed_out": True,
                "error": (
                    f"Execution exceeded {execution_timeout} seconds."
                )
            }
