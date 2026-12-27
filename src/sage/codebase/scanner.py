
from pathlib import Path
from collections import Counter


class CodebaseScanner:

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

    LANGUAGE_MAP = {
        ".py": "Python",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".html": "HTML",
        ".css": "CSS",
        ".json": "JSON",
        ".java": "Java",
        ".cpp": "C++",
        ".c": "C",
        ".go": "Go",
        ".rs": "Rust",
        ".php": "PHP",
        ".sql": "SQL"
    }

    IMPORTANT_FILES = {
        "README.md",
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        "package-lock.json",
        "tsconfig.json",
        "Dockerfile",
        ".gitignore"
    }

    def __init__(self, root_path: str):

        self.root = Path(root_path).resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise ValueError("Invalid project directory")

    def scan(self) -> dict:

        files = []
        directories = []
        language_counts = Counter()
        important_files = []

        for current_root, dirs, filenames in __import__("os").walk(
            self.root,
            followlinks=False
        ):

            dirs[:] = [
                directory for directory in dirs
                if directory not in self.EXCLUDED_DIRS
                and not (Path(current_root) / directory).is_symlink()
            ]

            current_path = Path(current_root)

            for directory in dirs:
                relative = (current_path / directory).relative_to(self.root)
                directories.append(str(relative))

            for filename in filenames:

                file_path = current_path / filename
                relative_path = file_path.relative_to(self.root)

                files.append(str(relative_path))

                extension = file_path.suffix.lower()

                if extension in self.LANGUAGE_MAP:
                    language_counts[self.LANGUAGE_MAP[extension]] += 1

                if filename in self.IMPORTANT_FILES:
                    important_files.append(str(relative_path))

        return {
            "project_root": str(self.root),
            "total_files": len(files),
            "total_directories": len(directories),
            "languages": dict(language_counts),
            "important_files": sorted(important_files),
            "files": sorted(files),
            "directories": sorted(directories)
        }
