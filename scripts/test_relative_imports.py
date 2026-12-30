
import tempfile
from pathlib import Path

from sage.codebase.dependency_analyzer import DependencyAnalyzer


def create_file(path: Path, content: str = ""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():

    with tempfile.TemporaryDirectory() as temp_dir:

        root = Path(temp_dir)

        # Create a sample Python package.
        create_file(root / "samplepkg" / "__init__.py")

        create_file(
            root / "samplepkg" / "utils.py",
            "def helper():\n    return True\n",
        )

        create_file(
            root / "samplepkg" / "core.py",
            """
from .utils import helper
from . import utils
""",
        )

        create_file(root / "samplepkg" / "subpkg" / "__init__.py")

        create_file(
            root / "samplepkg" / "subpkg" / "local.py",
            "VALUE = 10\n",
        )

        worker_file = root / "samplepkg" / "subpkg" / "worker.py"

        create_file(
            worker_file,
            """
from ..utils import helper
from . import local
""",
        )

        analyzer = DependencyAnalyzer(str(root))

        # Test 1: Single-dot relative import.
        core_result = analyzer.analyze_file(
            str(root / "samplepkg" / "core.py")
        )

        expected_core = {
            "samplepkg.utils",
        }

        actual_core = set(core_result["imports"])

        assert expected_core.issubset(actual_core), (
            f"Single-dot import failed: {actual_core}"
        )

        print("PASS: Single-dot relative imports")

        # Test 2: Double-dot relative import.
        worker_result = analyzer.analyze_file(str(worker_file))

        expected_worker = {
            "samplepkg.utils",
            "samplepkg.subpkg.local",
        }

        actual_worker = set(worker_result["imports"])

        assert expected_worker.issubset(actual_worker), (
            f"Double-dot relative imports failed: {actual_worker}"
        )

        print("PASS: Double-dot relative imports")

        # Test 3: Internal dependency classification.
        internal = set(worker_result["dependencies"]["internal"])

        assert expected_worker.issubset(internal), (
            f"Internal classification failed: {internal}"
        )

        print("PASS: Relative imports classified as internal")

        # Test 4: Invalid relative import level.
        invalid = analyzer.resolve_relative_import(
            file_path=str(worker_file),
            module_name="utils",
            level=10,
        )

        assert invalid is None, (
            f"Invalid relative import should return None, got {invalid}"
        )

        print("PASS: Invalid relative import level rejected")

        print("\nALL RELATIVE IMPORT TESTS PASSED")


if __name__ == "__main__":
    main()
