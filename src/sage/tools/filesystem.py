
from pathlib import Path


class FilesystemTool:

    def __init__(self, root_path: str):
        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

    def _resolve_path(self, relative_path: str = ".") -> Path:
        target = (self.root / relative_path).resolve()

        if not target.is_relative_to(self.root):
            raise PermissionError("Access outside project is forbidden")

        return target

    def list_files(self, relative_path: str = ".") -> list[str]:
        directory = self._resolve_path(relative_path)

        if not directory.is_dir():
            raise NotADirectoryError(relative_path)

        return sorted(
            item.name + ("/" if item.is_dir() else "")
            for item in directory.iterdir()
        )

    def read_file(self, relative_path: str) -> str:
        file_path = self._resolve_path(relative_path)

        if not file_path.is_file():
            raise FileNotFoundError(relative_path)

        return file_path.read_text(encoding="utf-8")

    def get_project_structure(self) -> list[str]:
        structure = []

        for path in sorted(self.root.rglob("*")):
            if any(part in {".git", "__pycache__"} for part in path.parts):
                continue

            relative = path.relative_to(self.root)

            structure.append(
                str(relative) + ("/" if path.is_dir() else "")
            )

        return structure
