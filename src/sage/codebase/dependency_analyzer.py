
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
        "build",
        ".next",
        ".pytest_cache",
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
            self.root / "src",
        ]

    def _get_source_root(self, file_path: Path):

        matching_roots = []

        for source_root in self.source_roots:

            source_root = source_root.resolve()

            try:
                file_path.relative_to(source_root)
                matching_roots.append(source_root)

            except ValueError:
                continue

        if not matching_roots:
            return None

        return max(
            matching_roots,
            key=lambda path: len(path.parts),
        )

    def _get_package_context(self, file_path: Path):

        source_root = self._get_source_root(file_path)

        if source_root is None:
            return None

        relative_path = file_path.relative_to(source_root)

        if file_path.name == "__init__.py":
            package_parts = relative_path.parent.parts

        else:
            package_parts = relative_path.parent.parts

        return {
            "source_root": source_root,
            "package_parts": package_parts,
        }

    def _module_exists(self, module_name: str) -> bool:

        if not module_name:
            return False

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

    def resolve_relative_import(
        self,
        file_path: str,
        module_name: str,
        level: int,
    ):

        path = Path(file_path).resolve()
        context = self._get_package_context(path)

        if context is None or level < 1:
            return None

        package_parts = list(context["package_parts"])

        remove_count = level - 1

        if remove_count > len(package_parts):
            return None

        if remove_count:
            package_parts = package_parts[:-remove_count]

        module_parts = (
            module_name.split(".")
            if module_name
            else []
        )

        resolved_parts = package_parts + module_parts

        if not resolved_parts:
            return None

        return ".".join(resolved_parts)

    def resolve_imports(self, file_path: str, parsed: dict) -> list:

        resolved_imports = []

        for detail in parsed["import_details"]:

            if detail["type"] == "import":

                resolved_imports.append(detail["module"])
                continue

            module_name = detail["module"]
            level = detail["level"]

            if level == 0:

                if module_name:
                    resolved_imports.append(module_name)

                continue

            resolved_module = self.resolve_relative_import(
                file_path=file_path,
                module_name=module_name,
                level=level,
            )

            if not resolved_module:
                continue

            # Handles: from . import utils
            if not module_name:

                for imported_name in detail["names"]:

                    name = imported_name["name"]

                    if name == "*":
                        continue

                    candidate = f"{resolved_module}.{name}"

                    if self._module_exists(candidate):
                        resolved_imports.append(candidate)

                continue

            resolved_imports.append(resolved_module)

        return sorted(set(resolved_imports))

    def is_internal(self, module_name: str) -> bool:

        return self._module_exists(module_name)

    def is_third_party(self, module_name: str) -> bool:

        top_level = module_name.split(".")[0]

        if top_level in self.package_map:
            return True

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

        imports = self.resolve_imports(
            file_path=file_path,
            parsed=parsed,
        )

        dependencies = {
            "standard_library": [],
            "third_party": [],
            "internal": [],
            "unknown": [],
        }

        for module in imports:

            category = self.classify_import(module)
            dependencies[category].append(module)

        for category in dependencies:

            dependencies[category] = sorted(
                set(dependencies[category])
            )

        return {
            "file": parsed["file"],
            "imports": imports,
            "dependencies": dependencies,
        }

    def analyze_project(self) -> dict:

        project_dependencies = {
            "standard_library": set(),
            "third_party": set(),
            "internal": set(),
            "unknown": set(),
        }

        analyzed_files = 0

        for current_root, dirs, filenames in os.walk(
            self.root,
            followlinks=False,
        ):

            current_path = Path(current_root)

            dirs[:] = [
                directory
                for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (current_path / directory).is_symlink()
            ]

            for filename in filenames:

                if not filename.endswith(".py"):
                    continue

                file_path = current_path / filename

                if file_path.is_symlink():
                    continue

                try:
                    result = self.analyze_file(str(file_path))

                except (
                    SyntaxError,
                    UnicodeDecodeError,
                    OSError,
                    ValueError,
                ):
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
            },
        }
