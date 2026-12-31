
import ast
import io
import tokenize
from pathlib import Path


class QualityChecker:
    """
    Performs deterministic static quality checks on Python projects.

    Checks:
    - Python syntax errors
    - Bare except clauses
    - eval() and exec() usage
    - TODO and FIXME comments
    """

    def __init__(self, max_file_size: int = 1_000_000):
        if max_file_size <= 0:
            raise ValueError("Maximum file size must be greater than zero.")

        self.max_file_size = max_file_size

        self.excluded_directories = {
            ".git",
            ".venv",
            "venv",
            "__pycache__",
            "node_modules",
            ".pytest_cache",
            "site-packages",
        }

    def _create_issue(
        self,
        file_path: str,
        line: int,
        severity: str,
        category: str,
        message: str,
    ) -> dict:
        return {
            "file": file_path,
            "line": line,
            "severity": severity,
            "category": category,
            "message": message,
        }

    def _inspect_ast(
        self,
        tree: ast.AST,
        relative_path: str,
    ) -> list:
        issues = []

        for node in ast.walk(tree):

            if isinstance(node, ast.ExceptHandler) and node.type is None:
                issues.append(
                    self._create_issue(
                        relative_path,
                        node.lineno,
                        "warning",
                        "bare_except",
                        "Bare except clause detected. Catch specific exceptions.",
                    )
                )

            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in {"eval", "exec"}:
                        issues.append(
                            self._create_issue(
                                relative_path,
                                node.lineno,
                                "warning",
                                "dynamic_execution",
                                f"Use of {node.func.id}() detected.",
                            )
                        )

        return issues

    def _inspect_comments(
        self,
        source: str,
        relative_path: str,
    ) -> list:
        issues = []

        try:
            tokens = tokenize.generate_tokens(
                io.StringIO(source).readline
            )

            for token in tokens:
                if token.type != tokenize.COMMENT:
                    continue

                comment = token.string.upper()

                if "TODO" in comment:
                    issues.append(
                        self._create_issue(
                            relative_path,
                            token.start[0],
                            "info",
                            "todo",
                            "TODO comment detected.",
                        )
                    )

                if "FIXME" in comment:
                    issues.append(
                        self._create_issue(
                            relative_path,
                            token.start[0],
                            "warning",
                            "fixme",
                            "FIXME comment detected.",
                        )
                    )

        except (tokenize.TokenError, IndentationError):
            pass

        return issues

    def inspect_file(
        self,
        file_path: str,
        project_root: str = None,
    ) -> dict:
        path = Path(file_path).resolve(strict=True)

        if not path.is_file():
            raise ValueError("Target must be a file.")

        if path.suffix.lower() != ".py":
            raise ValueError("Only Python files are supported.")

        if project_root is not None:
            root = Path(project_root).resolve(strict=True)

            if not root.is_dir():
                raise NotADirectoryError(root)

            if not path.is_relative_to(root):
                raise PermissionError(
                    "File is outside the project directory."
                )

            relative_path = str(path.relative_to(root))
        else:
            relative_path = path.name

        if path.stat().st_size > self.max_file_size:
            return {
                "success": False,
                "file": relative_path,
                "issues": [
                    self._create_issue(
                        relative_path,
                        0,
                        "error",
                        "file_too_large",
                        "File exceeds the configured size limit.",
                    )
                ],
            }

        try:
            source = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            return {
                "success": False,
                "file": relative_path,
                "issues": [
                    self._create_issue(
                        relative_path,
                        0,
                        "error",
                        "file_read_error",
                        str(error),
                    )
                ],
            }

        issues = []

        try:
            tree = ast.parse(
                source,
                filename=relative_path,
            )

            issues.extend(
                self._inspect_ast(tree, relative_path)
            )

        except SyntaxError as error:
            issues.append(
                self._create_issue(
                    relative_path,
                    error.lineno or 0,
                    "error",
                    "syntax_error",
                    error.msg,
                )
            )

        issues.extend(
            self._inspect_comments(source, relative_path)
        )

        return {
            "success": not any(
                issue["severity"] == "error"
                for issue in issues
            ),
            "file": relative_path,
            "issues": issues,
        }

    def inspect_project(self, project_path: str) -> dict:
        root = Path(project_path).resolve(strict=True)

        if not root.is_dir():
            raise NotADirectoryError(root)

        python_files = []

        for path in root.rglob("*.py"):
            if any(
                part in self.excluded_directories
                for part in path.relative_to(root).parts
            ):
                continue

            if path.is_symlink():
                continue

            python_files.append(path)

        all_issues = []
        files_checked = 0
        files_failed = 0

        for path in sorted(python_files):
            result = self.inspect_file(
                str(path),
                project_root=str(root),
            )

            files_checked += 1
            all_issues.extend(result["issues"])

            if not result["success"]:
                files_failed += 1

        summary = {
            "files_checked": files_checked,
            "files_failed": files_failed,
            "errors": sum(
                issue["severity"] == "error"
                for issue in all_issues
            ),
            "warnings": sum(
                issue["severity"] == "warning"
                for issue in all_issues
            ),
            "info": sum(
                issue["severity"] == "info"
                for issue in all_issues
            ),
        }

        return {
            "success": summary["errors"] == 0,
            "project_path": str(root),
            "summary": summary,
            "issues": all_issues,
        }
