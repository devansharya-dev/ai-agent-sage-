
import ast
import os
from pathlib import Path


class CodeSearchTool:

    EXCLUDED_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        ".next"
    }

    def __init__(self, root_path: str):

        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

    def _walk(self):

        for current_root, dirs, filenames in os.walk(
            self.root,
            followlinks=False
        ):

            dirs[:] = [
                directory
                for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (Path(current_root) / directory).is_symlink()
            ]

            yield current_root, filenames

    def _is_safe_file(self, file_path: Path) -> bool:

        filename = file_path.name.lower()

        if filename == ".env" or filename.startswith(".env."):
            return False

        if file_path.suffix.lower() in {
            ".pem", ".key", ".p12", ".pfx"
        }:
            return False

        try:
            return file_path.stat().st_size <= 1_000_000
        except OSError:
            return False

    def search_text(self, query: str) -> list[dict]:

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        results = []

        for current_root, filenames in self._walk():

            for filename in filenames:

                file_path = Path(current_root) / filename

                if not self._is_safe_file(file_path):
                    continue

                try:
                    lines = file_path.read_text(
                        encoding="utf-8"
                    ).splitlines()

                except (UnicodeDecodeError, OSError):
                    continue

                for line_number, line in enumerate(lines, start=1):

                    if query.casefold() in line.casefold():

                        results.append({
                            "file": str(
                                file_path.relative_to(self.root)
                            ),
                            "line": line_number,
                            "content": line.strip()
                        })

        return results

    def search_symbol(self, symbol_name: str) -> list[dict]:

        if not symbol_name.strip():
            raise ValueError("Symbol name cannot be empty.")

        results = []

        for current_root, filenames in self._walk():

            for filename in filenames:

                if not filename.endswith(".py"):
                    continue

                file_path = Path(current_root) / filename

                if not self._is_safe_file(file_path):
                    continue

                try:
                    source = file_path.read_text(encoding="utf-8")
                    tree = ast.parse(source)

                except (SyntaxError, UnicodeDecodeError, OSError):
                    continue

                for node in ast.walk(tree):

                    if isinstance(
                        node,
                        (
                            ast.FunctionDef,
                            ast.AsyncFunctionDef,
                            ast.ClassDef
                        )
                    ) and node.name == symbol_name:

                        results.append({
                            "file": str(
                                file_path.relative_to(self.root)
                            ),
                            "symbol": node.name,
                            "type": (
                                "class"
                                if isinstance(node, ast.ClassDef)
                                else "function"
                            ),
                            "line": node.lineno
                        })

        return results
