
from sage.codebase.context import CodebaseContext
from sage.codebase.context_retriever import ContextRetriever
from sage.codebase.dependency_retriever import DependencyRetriever


def main():

    print("Building project context...")

    context = CodebaseContext(r"D:\ai-agent").build()

    file_retriever = ContextRetriever()
    dependency_retriever = DependencyRetriever()

    objective = "Understand sandbox validator and validate workspace syntax"

    seeds = file_retriever.retrieve(
        objective=objective,
        codebase_context=context,
        top_k=3,
    )

    print("\n========== SEED FILES ==========")

    for seed in seeds:
        print(seed["file"], "Score:", seed["score"])

    related = dependency_retriever.retrieve_related(
        codebase_context=context,
        seed_results=seeds,
        max_results=10,
    )

    print("\n========== RELATED FILES ==========")

    for item in related:

        print("\nFile:", item["file"])
        print("Relationship:", item["relationship"])
        print("Classes:", item["classes"])
        print("Functions:", item["functions"])

    assert len(seeds) > 0, "No seed files retrieved."

    validator_seed = any(
        seed["file"].replace("\\", "/").endswith(
            "sandbox/validator.py"
        )
        for seed in seeds
    )

    assert validator_seed, "Validator was not retrieved."

    orchestrator_related = any(
        item["file"].replace("\\", "/").endswith(
            "core/orchestrator.py"
        )
        for item in related
    )

    assert orchestrator_related, (
        "Orchestrator was not found as a dependent of validator."
    )

    print("\nPASS: Validator seed retrieved")
    print("PASS: Reverse dependency discovered")
    print("\nALL DEPENDENCY RETRIEVER TESTS PASSED")


if __name__ == "__main__":
    main()
