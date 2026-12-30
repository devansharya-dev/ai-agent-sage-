
from pathlib import Path


class ContextBudgetManager:
    """
    Builds a task-relevant code context within an estimated token budget.
    """

    def __init__(
        self,
        max_tokens: int = 6000,
        chars_per_token: int = 4,
        max_file_tokens: int = 2000,
    ):
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or max_tokens < 1:
            raise ValueError("max_tokens must be a positive integer.")

        if not isinstance(chars_per_token, int) or isinstance(chars_per_token, bool) or chars_per_token < 1:
            raise ValueError("chars_per_token must be a positive integer.")

        if not isinstance(max_file_tokens, int) or isinstance(max_file_tokens, bool) or max_file_tokens < 1:
            raise ValueError("max_file_tokens must be a positive integer.")

        self.max_tokens = max_tokens
        self.chars_per_token = chars_per_token
        self.max_file_tokens = max_file_tokens

    def estimate_tokens(self, text: str) -> int:
        if not isinstance(text, str):
            raise ValueError("Text must be a string.")

        if not text:
            return 0

        return (len(text) + self.chars_per_token - 1) // self.chars_per_token

    def _read_file(self, project_root: Path, relative_path: str):
        candidate = project_root / relative_path

        if candidate.is_symlink():
            raise ValueError("Symbolic links are not allowed.")

        resolved = candidate.resolve(strict=True)

        if not resolved.is_relative_to(project_root):
            raise ValueError("File path is outside the project root.")

        if not resolved.is_file():
            raise ValueError("Path is not a file.")

        return resolved.read_text(encoding="utf-8")

    def build_context(
        self,
        merged_results: list,
        project_root: str,
    ) -> dict:

        if not isinstance(merged_results, list):
            raise ValueError("merged_results must be a list.")

        root = Path(project_root).resolve(strict=True)

        if not root.is_dir():
            raise ValueError("project_root must be a directory.")

        selected_files = []
        skipped_files = []
        total_tokens = 0

        for item in merged_results:
            if not isinstance(item, dict):
                continue

            relative_path = item.get("file")

            if not isinstance(relative_path, str) or not relative_path:
                continue

            try:
                content = self._read_file(root, relative_path)
            except (OSError, ValueError, UnicodeError) as error:
                skipped_files.append({
                    "file": relative_path,
                    "reason": str(error),
                })
                continue

            file_budget = min(
                self.max_file_tokens,
                self.max_tokens - total_tokens,
            )

            if file_budget <= 0:
                skipped_files.append({
                    "file": relative_path,
                    "reason": "Context budget exhausted.",
                })
                continue

            estimated_tokens = self.estimate_tokens(content)
            truncated = False

            if estimated_tokens > file_budget:
                max_chars = file_budget * self.chars_per_token
                content = content[:max_chars]
                truncated = True

            used_tokens = self.estimate_tokens(content)

            if used_tokens > file_budget:
                skipped_files.append({
                    "file": relative_path,
                    "reason": "File could not fit within remaining budget.",
                })
                continue

            selected_files.append({
                "file": relative_path,
                "score": item.get("score", 0),
                "source": item.get("source", "unknown"),
                "relationship": item.get("relationship", []),
                "content": content,
                "estimated_tokens": used_tokens,
                "truncated": truncated,
            })

            total_tokens += used_tokens

        return {
            "files": selected_files,
            "skipped_files": skipped_files,
            "total_tokens": total_tokens,
            "max_tokens": self.max_tokens,
            "remaining_tokens": self.max_tokens - total_tokens,
            "file_count": len(selected_files),
        }
