
import shutil
import uuid
from pathlib import Path


class SandboxManager:

    EXCLUDED_DIRS = {
        ".git",
        "__pycache__",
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

    def __init__(self, sandbox_root: str):

        self.sandbox_root = Path(sandbox_root).resolve()
        self.sandbox_root.mkdir(parents=True, exist_ok=True)

    def _should_skip(self, path: Path) -> bool:

        name = path.name.lower()

        if path.is_symlink():
            return True

        if path.is_dir() and name in self.EXCLUDED_DIRS:
            return True

        if name == ".env" or (
            name.startswith(".env.")
            and name != ".env.example"
        ):
            return True

        if path.suffix.lower() in self.EXCLUDED_EXTENSIONS:
            return True

        return False

    def _copy_project(self, source: Path, destination: Path):

        destination.mkdir(parents=True, exist_ok=True)

        for item in source.iterdir():

            if self._should_skip(item):
                continue

            target = destination / item.name

            if item.is_dir():
                self._copy_project(item, target)

            elif item.is_file():
                shutil.copy2(item, target)

    def create_workspace(
        self,
        project_path: str,
        task_id: str = None
    ) -> Path:

        source = Path(project_path).resolve()

        if not source.exists() or not source.is_dir():
            raise ValueError("Invalid project directory.")

        # Prevent recursive copying when sandbox is inside source.
        if self.sandbox_root.is_relative_to(source):
            raise ValueError(
                "Sandbox directory cannot be inside the source project."
            )

        workspace_id = task_id or str(uuid.uuid4())

        if (
            not workspace_id
            or workspace_id in {".", ".."}
            or Path(workspace_id).name != workspace_id
            or "/" in workspace_id
            or "\\" in workspace_id
        ):
            raise ValueError("Invalid workspace ID.")

        workspace = self.sandbox_root / workspace_id

        if workspace.exists():
            raise FileExistsError(
                f"Workspace already exists: {workspace}"
            )

        try:
            self._copy_project(source, workspace)

        except Exception:
            if workspace.exists():
                shutil.rmtree(workspace)
            raise

        return workspace

    def cleanup_workspace(self, workspace_path: str):

        workspace = Path(workspace_path).resolve()

        if workspace == self.sandbox_root:
            raise PermissionError(
                "Cannot delete the sandbox root."
            )

        if not workspace.is_relative_to(self.sandbox_root):
            raise PermissionError(
                "Cannot delete a workspace outside sandbox root."
            )

        if not workspace.exists():
            raise FileNotFoundError(workspace)

        if workspace.is_symlink():
            raise PermissionError(
                "Cannot clean up a symbolic link."
            )

        shutil.rmtree(workspace)

        return "Workspace deleted successfully."
