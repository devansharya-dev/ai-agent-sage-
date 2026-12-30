
from pathlib import Path

from sage.codebase.scanner import CodebaseScanner
from sage.codebase.parser import CodeParser
from sage.codebase.dependency_analyzer import DependencyAnalyzer


class CodebaseContext:

    def __init__(self, root_path: str):

        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

        self.scanner = CodebaseScanner(str(self.root))
        self.parser = CodeParser()
        self.dependency_analyzer = DependencyAnalyzer(str(self.root))

    def build(self) -> dict:

        scan_result = self.scanner.scan()

        file_details = {}
        analysis_errors = []

        all_dependencies = {
            "standard_library": set(),
            "third_party": set(),
            "internal": set(),
            "unknown": set(),
        }

        total_functions = 0
        total_classes = 0
        analyzed_python_files = 0

        for relative_path in scan_result["files"]:

            file_path = self.root / relative_path

            if file_path.suffix.lower() != ".py":
                continue

            try:

                parsed = self.parser.parse_file(str(file_path))

                dependency_result = (
                    self.dependency_analyzer.analyze_file(
                        str(file_path)
                    )
                )

                file_details[relative_path] = {
                    "file": relative_path,
                    "imports": parsed["imports"],
                    "import_details": parsed["import_details"],
                    "functions": parsed["functions"],
                    "classes": parsed["classes"],
                    "dependencies": dependency_result["dependencies"],
                }

                analyzed_python_files += 1
                total_functions += len(parsed["functions"])
                total_classes += len(parsed["classes"])

                for category, modules in (
                    dependency_result["dependencies"].items()
                ):

                    all_dependencies[category].update(modules)

            except (
                SyntaxError,
                UnicodeDecodeError,
                OSError,
                ValueError,
            ) as error:

                analysis_errors.append({
                    "file": relative_path,
                    "error_type": type(error).__name__,
                    "message": str(error),
                })

        dependency_summary = {
            category: sorted(modules)
            for category, modules in all_dependencies.items()
        }

        return {
            "project": {
                "root": str(self.root),
                "total_files": scan_result["total_files"],
                "total_directories": scan_result["total_directories"],
                "languages": scan_result["languages"],
                "important_files": scan_result["important_files"],
            },

            "analysis": {
                "analyzed_python_files": analyzed_python_files,
                "failed_python_files": len(analysis_errors),
                "total_functions": total_functions,
                "total_classes": total_classes,
            },

            "dependencies": dependency_summary,

            "files": file_details,

            "errors": analysis_errors,
        }
