
import tempfile
from pathlib import Path

from sage.codebase.context_budget import ContextBudgetManager


def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)

        (root / "validator.py").write_text(
            "def validate():\n    return True\n",
            encoding="utf-8",
        )

        (root / "executor.py").write_text(
            "def execute():\n    return 'done'\n",
            encoding="utf-8",
        )

        (root / "large.py").write_text(
            "x = 1\n" * 1000,
            encoding="utf-8",
        )

        merged_results = [
            {
                "file": "validator.py",
                "score": 20,
                "source": "direct",
                "relationship": [],
            },
            {
                "file": "executor.py",
                "score": 13,
                "source": "direct",
                "relationship": [],
            },
            {
                "file": "large.py",
                "score": 5,
                "source": "dependency",
                "relationship": ["dependent_of:validator.py"],
            },
        ]

        manager = ContextBudgetManager(
            max_tokens=30,
            chars_per_token=4,
            max_file_tokens=15,
        )

        result = manager.build_context(
            merged_results=merged_results,
            project_root=str(root),
        )

        print("\n========== CONTEXT BUDGET ==========")
        print("Files included:", result["file_count"])
        print("Estimated tokens:", result["total_tokens"])
        print("Maximum tokens:", result["max_tokens"])
        print("Remaining tokens:", result["remaining_tokens"])

        for item in result["files"]:
            print(
                f"\nFile: {item['file']}"
                f"\nTokens: {item['estimated_tokens']}"
                f"\nTruncated: {item['truncated']}"
            )

        print("\nSkipped files:", result["skipped_files"])

        assert result["total_tokens"] <= 30
        assert result["file_count"] >= 1
        assert result["files"][0]["file"] == "validator.py"
        assert result["remaining_tokens"] >= 0

        print("\nPASS: Token budget respected")
        print("PASS: Highest priority file included")
        print("PASS: Remaining budget calculated")
        print("\nALL CONTEXT BUDGET TESTS PASSED")


if __name__ == "__main__":
    main()
