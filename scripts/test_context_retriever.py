
from sage.codebase.context import CodebaseContext
from sage.codebase.context_retriever import ContextRetriever


def main():

    project_root = r"D:\ai-agent"

    print("Building codebase context...")

    context = CodebaseContext(project_root).build()

    retriever = ContextRetriever()

    objective = "Understand sandbox validator and validate workspace syntax"

    print("\nOBJECTIVE:")
    print(objective)

    results = retriever.retrieve(
        objective=objective,
        codebase_context=context,
        top_k=5,
    )

    print("\n========== RETRIEVAL RESULTS ==========")

    for index, result in enumerate(results, start=1):

        print(f"\nRANK {index}")
        print("File:", result["file"])
        print("Score:", result["score"])
        print("Matched terms:", result["matched_terms"])
        print("Score breakdown:", result["score_breakdown"])
        print("Classes:", result["classes"])
        print("Functions:", result["functions"])

    assert len(results) > 0, "No relevant files retrieved."

    expected_file = "src\\sage\\sandbox\\validator.py"

    assert results[0]["file"] == expected_file, (
        "Expected validator.py to rank first, "
        f"but got {results[0]['file']}"
    )

    print("\nPASS: Relevant validator file ranked first")

    # Test invalid input.
    try:
        retriever.retrieve("", context)
        raise AssertionError("Empty objective was accepted.")

    except ValueError:
        print("PASS: Empty objective rejected")

    try:
        retriever.retrieve("sandbox validator", context, top_k=0)
        raise AssertionError("Invalid top_k was accepted.")

    except ValueError:
        print("PASS: Invalid top_k rejected")

    print("\nALL CONTEXT RETRIEVER TESTS PASSED")


if __name__ == "__main__":
    main()
