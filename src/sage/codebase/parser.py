
import ast
from pathlib import Path


class CodeParser:

    def parse_file(self, file_path: str) -> dict:

        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(file_path)

        if path.suffix != ".py":
            raise ValueError("Only Python files are supported.")

        source = path.read_text(encoding="utf-8")

        tree = ast.parse(source, filename=str(path))

        imports = []
        functions = []
        classes = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)

            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")

            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append({
                    "name": node.name,
                    "line": node.lineno,
                    "async": isinstance(node, ast.AsyncFunctionDef)
                })

            elif isinstance(node, ast.ClassDef):
                classes.append({
                    "name": node.name,
                    "line": node.lineno
                })

        return {
            "file": str(path),
            "imports": sorted(set(imports)),
            "functions": functions,
            "classes": classes
        }
