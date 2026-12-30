
from sage.codebase.context_merger import ContextMerger


def main():
    merger = ContextMerger()

    seed_results = [
        {
            "file": "src/sage/sandbox/validator.py",
            "score": 20,
            "matched_terms": ["sandbox", "validator"],
            "score_breakdown": {"path": 8, "symbols": 12},
            "classes": ["SandboxValidator"],
            "functions": ["SandboxValidator.validate_workspace"],
            "dependencies": {},
        },
        {
            "file": "src/sage/sandbox/executor.py",
            "score": 13,
            "matched_terms": ["sandbox", "executor"],
            "score_breakdown": {"path": 8, "symbols": 5},
            "classes": ["SandboxExecutor"],
            "functions": ["SandboxExecutor.execute_python"],
            "dependencies": {},
        },
    ]

    related_results = [
        {
            "file": "src/sage/core/orchestrator.py",
            "relationship": [
                "dependent_of:src/sage/sandbox/validator.py"
            ],
            "classes": ["Orchestrator"],
            "functions": ["Orchestrator._finalize_sandbox"],
            "dependencies": {},
        },
        {
            # Duplicate: should not appear twice.
            "file": "src/sage/sandbox/validator.py",
            "relationship": [
                "dependent_of:src/sage/sandbox/executor.py"
            ],
            "classes": ["SandboxValidator"],
            "functions": [],
            "dependencies": {},
        },
    ]

    results = merger.merge(
        seed_results=seed_results,
        related_results=related_results,
        max_results=10,
    )

    print("\n========== MERGED CONTEXT ==========")

    for item in results:
        print(f"\nFile: {item['file']}")
        print(f"Score: {item['score']}")
        print(f"Source: {item['source']}")
        print(f"Relationships: {item['relationship']}")

    # Verify direct results retain their scores.
    assert results[0]["file"] == "src/sage/sandbox/validator.py"
    assert results[0]["score"] == 20

    # Verify dependency result was included.
    orchestrator = next(
        item for item in results
        if item["file"] == "src/sage/core/orchestrator.py"
    )
    assert orchestrator["source"] == "dependency"

    # Verify duplicate removal.
    validator_count = sum(
        item["file"] == "src/sage/sandbox/validator.py"
        for item in results
    )
    assert validator_count == 1

    # Verify direct result retained dependency relationship.
    assert results[0]["relationship"]

    print("\nPASS: Direct relevance scores preserved")
    print("PASS: Dependency results merged")
    print("PASS: Duplicate files removed")
    print("PASS: Relationships preserved")
    print("\nALL CONTEXT MERGER TESTS PASSED")


if __name__ == "__main__":
    main()
