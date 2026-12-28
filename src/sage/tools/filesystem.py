
from pathlib import Path


class FilesystemTool:

    SENSITIVE_EXTENSIONS = {
        ".pem",
        ".key",
        ".p12",
        ".pfx"
    }

    SAFE_ENV_FILES = {
        ".env.example"
    }

    def __init__(self, root_path: str):

        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

    def _resolve_path(self, relative_path: str = ".") -> Path:

        target = (self.root / relative_path).resolve()

        if not target.is_relative_to(self.root):
            raise PermissionError(
                "Access outside project is forbidden"
            )

        return target

    def _is_sensitive_file(self, file_path: Path) -> bool:

        filename = file_path.name.lower()

        if filename in self.SAFE_ENV_FILES:
            return False

        if filename == ".env" or filename.startswith(".env."):
            return True

        if file_path.suffix.lower() in self.SENSITIVE_EXTENSIONS:
            return True

        return False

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

        if self._is_sensitive_file(file_path):
            raise PermissionError(
                "Reading sensitive files is forbidden."
            )

        if not file_path.is_file():
            raise FileNotFoundError(relative_path)

        return file_path.read_text(encoding="utf-8")

    def create_file(
        self,
        relative_path: str,
        content: str
    ) -> str:

        file_path = self._resolve_path(relative_path)

        if self._is_sensitive_file(file_path):
            raise PermissionError(
                "Creating sensitive files is forbidden."
            )

        if file_path.exists():
            raise FileExistsError(
                f"File already exists: {relative_path}"
            )

        if not file_path.parent.is_dir():
            raise FileNotFoundError(
                "Parent directory does not exist."
            )

        with file_path.open("x", encoding="utf-8") as file:
            file.write(content)

        return f"File created successfully: {relative_path}"

    def update_file(
        self,
        relative_path: str,
        content: str
    ) -> str:

        file_path = self._resolve_path(relative_path)

        if self._is_sensitive_file(file_path):
            raise PermissionError(
                "Modifying sensitive files is forbidden."
            )

        if not file_path.exists():
            raise FileNotFoundError(relative_path)

        if not file_path.is_file():
            raise IsADirectoryError(relative_path)

        with file_path.open("w", encoding="utf-8") as file:
            file.write(content)

        return f"File updated successfully: {relative_path}"

    def get_project_structure(self) -> list[str]:

        structure = []

        for path in sorted(self.root.rglob("*")):

            if any(
                part in {".git", "__pycache__"}
                for part in path.parts
            ):
                continue

            relative = path.relative_to(self.root)

            structure.append(
                str(relative) + ("/" if path.is_dir() else "")
            )

        return structure
