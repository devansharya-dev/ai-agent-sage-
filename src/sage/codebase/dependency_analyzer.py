
import sys
import os
import importlib.util

from pathlib import Path
from importlib.metadata import packages_distributions

from sage.codebase.parser import CodeParser


class DependencyAnalyzer:

    EXCLUDED_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build"
    }

    def __init__(self, root_path: str):

        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

        self.parser = CodeParser()

        self.stdlib_modules = sys.stdlib_module_names
        self.package_map = packages_distributions()

        self.source_roots = [
            self.root,
            self.root / "src"
        ]

    def is_internal(self, module_name: str) -> bool:

        for source_root in self.source_roots:

            module_path = (
                source_root / module_name.replace(".", os.sep)
            )

            if (
                module_path.with_suffix(".py").is_file()
                or (module_path / "__init__.py").is_file()
            ):
                return True

        return False

    def is_third_party(self, module_name: str) -> bool:

        top_level = module_name.split(".")[0]

        # Check installed distribution metadata
        if top_level in self.package_map:
            return True

        # Fallback: check whether Python can locate the module
        try:
            module_spec = importlib.util.find_spec(top_level)

            if module_spec is not None:
                return True

        except (ImportError, ModuleNotFoundError, ValueError):
            pass

        return False

    def classify_import(self, module_name: str) -> str:

        if not module_name:
            return "unknown"

        top_level = module_name.split(".")[0]

        if top_level in self.stdlib_modules:
            return "standard_library"

        if self.is_internal(module_name):
            return "internal"

        if self.is_third_party(module_name):
            return "third_party"

        return "unknown"

    def analyze_file(self, file_path: str) -> dict:

        parsed = self.parser.parse_file(file_path)

        dependencies = {
            "standard_library": [],
            "third_party": [],
            "internal": [],
            "unknown": []
        }

        for module in parsed["imports"]:

            category = self.classify_import(module)

            dependencies[category].append(module)

        for category in dependencies:
            dependencies[category] = sorted(
                set(dependencies[category])
            )

        return {
            "file": parsed["file"],
            "dependencies": dependencies
        }

    def analyze_project(self) -> dict:

        project_dependencies = {
            "standard_library": set(),
            "third_party": set(),
            "internal": set(),
            "unknown": set()
        }

        analyzed_files = 0

        for current_root, dirs, filenames in os.walk(
            self.root,
            followlinks=False
        ):

            dirs[:] = [
                directory for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (Path(current_root) / directory).is_symlink()
            ]

            for filename in filenames:

                if not filename.endswith(".py"):
                    continue

                file_path = Path(current_root) / filename

                try:
                    result = self.analyze_file(str(file_path))

                except (SyntaxError, UnicodeDecodeError, OSError):
                    continue

                analyzed_files += 1

                for category, modules in result["dependencies"].items():
                    project_dependencies[category].update(modules)

        return {
            "project_root": str(self.root),
            "analyzed_files": analyzed_files,
            "dependencies": {
                category: sorted(modules)
                for category, modules in project_dependencies.items()
            }
        }
