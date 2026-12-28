
import difflib
from pathlib import Path


class PatchManager:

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

    MAX_FILE_SIZE = 1_000_000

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

    def _collect_files(self, root: Path) -> dict:

        files = {}

        for path in root.rglob("*"):

            if self._should_skip(path):
                continue

            if not path.is_file():
                continue

            relative = path.relative_to(root)

            if any(
                part in self.EXCLUDED_DIRS
                for part in relative.parts
            ):
                continue

            resolved = path.resolve(strict=True)

            if not resolved.is_relative_to(root):
                raise PermissionError(
                    f"File outside project detected: {relative}"
                )

            if resolved.stat().st_size > self.MAX_FILE_SIZE:
                continue

            files[str(relative)] = resolved

        return files

    def compare_projects(
        self,
        original_path: str,
        sandbox_path: str
    ) -> list:

        original = Path(original_path).resolve(strict=True)
        sandbox = Path(sandbox_path).resolve(strict=True)

        if not original.is_dir() or not sandbox.is_dir():
            raise NotADirectoryError(
                "Original and sandbox paths must be directories."
            )

        if original == sandbox:
            raise ValueError(
                "Original and sandbox cannot be the same directory."
            )

        original_files = self._collect_files(original)
        sandbox_files = self._collect_files(sandbox)

        changes = []

        all_paths = sorted(
            set(original_files) | set(sandbox_files)
        )

        for relative_path in all_paths:

            original_file = original_files.get(relative_path)
            sandbox_file = sandbox_files.get(relative_path)

            if original_file is None:

                status = "added"

            elif sandbox_file is None:

                status = "deleted"

            else:

                try:
                    original_content = original_file.read_bytes()
                    sandbox_content = sandbox_file.read_bytes()

                except OSError as error:
                    raise RuntimeError(
                        f"Could not compare {relative_path}: {error}"
                    ) from error

                if original_content == sandbox_content:
                    continue

                status = "modified"

            changes.append({
                "path": relative_path,
                "status": status
            })

        return changes

    def generate_diff(
        self,
        original_path: str,
        sandbox_path: str,
        relative_path: str
    ) -> str:

        original = Path(original_path).resolve(strict=True)
        sandbox = Path(sandbox_path).resolve(strict=True)

        if not original.is_dir() or not sandbox.is_dir():
            raise NotADirectoryError(
                "Original and sandbox paths must be directories."
            )

        relative = Path(relative_path)

        if relative.is_absolute() or ".." in relative.parts:
            raise PermissionError("Invalid relative file path.")

        original_file = original / relative
        sandbox_file = sandbox / relative

        for file_path in (original_file, sandbox_file):

            if file_path.is_symlink():
                raise PermissionError(
                    "Symbolic links are not allowed."
                )

            if file_path.exists():
                resolved = file_path.resolve(strict=True)

                if not resolved.is_relative_to(
                    original if file_path == original_file else sandbox
                ):
                    raise PermissionError(
                        "File is outside its project directory."
                    )

                if not resolved.is_file():
                    raise ValueError("Expected a regular file.")

                if resolved.stat().st_size > self.MAX_FILE_SIZE:
                    raise ValueError("File exceeds maximum allowed size.")

                if self._should_skip(resolved):
                    raise PermissionError(
                        "Sensitive or excluded file."
                    )

        if not original_file.exists() and not sandbox_file.exists():
            raise FileNotFoundError(relative_path)

        try:

            original_lines = (
                original_file.read_text(encoding="utf-8").splitlines(
                    keepends=True
                )
                if original_file.exists()
                else []
            )

            sandbox_lines = (
                sandbox_file.read_text(encoding="utf-8").splitlines(
                    keepends=True
                )
                if sandbox_file.exists()
                else []
            )

        except UnicodeDecodeError as error:
            raise ValueError(
                "Binary files cannot be displayed as text diffs."
            ) from error

        diff = difflib.unified_diff(
            original_lines,
            sandbox_lines,
            fromfile=f"original/{relative_path}",
            tofile=f"sandbox/{relative_path}"
        )

        return "".join(diff)
