
class ContextMerger:
    """
    Combines direct context retrieval and dependency retrieval
    into one ranked, deduplicated context list.
    """

    def merge(
        self,
        seed_results: list,
        related_results: list,
        max_results: int = 10,
        dependency_weight: float = 0.35,
    ) -> list:

        if not isinstance(seed_results, list):
            raise ValueError("seed_results must be a list.")

        if not isinstance(related_results, list):
            raise ValueError("related_results must be a list.")

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or max_results < 1
        ):
            raise ValueError("max_results must be a positive integer.")

        if (
            not isinstance(dependency_weight, (int, float))
            or isinstance(dependency_weight, bool)
            or not 0 <= dependency_weight <= 1
        ):
            raise ValueError("dependency_weight must be between 0 and 1.")

        merged = {}

        # Add directly retrieved files.
        for item in seed_results:
            if not isinstance(item, dict):
                continue

            file_path = item.get("file")
            if not isinstance(file_path, str) or not file_path:
                continue

            merged[file_path] = {
                "file": file_path,
                "score": float(item.get("score", 0)),
                "source": "direct",
                "matched_terms": item.get("matched_terms", []),
                "score_breakdown": item.get("score_breakdown", {}),
                "relationship": [],
                "classes": item.get("classes", []),
                "functions": item.get("functions", []),
                "dependencies": item.get("dependencies", {}),
            }

        # Add dependency-related files.
        for item in related_results:
            if not isinstance(item, dict):
                continue

            file_path = item.get("file")
            if not isinstance(file_path, str) or not file_path:
                continue

            relationships = item.get("relationship", [])
            if not isinstance(relationships, list):
                relationships = []

            if file_path in merged:
                # A file already found directly should retain its
                # direct relevance score and source.
                merged[file_path]["relationship"] = sorted(
                    set(merged[file_path]["relationship"])
                    | set(relationships)
                )
                continue

            # Related files receive a lower score than direct matches.
            relationship_bonus = sum(
                3 if str(rel).startswith("dependent_of:") else 2
                for rel in relationships
            )

            merged[file_path] = {
                "file": file_path,
                "score": relationship_bonus * dependency_weight,
                "source": "dependency",
                "matched_terms": [],
                "score_breakdown": {
                    "dependency_relationship": relationship_bonus,
                    "dependency_weight": dependency_weight,
                },
                "relationship": sorted(set(relationships)),
                "classes": item.get("classes", []),
                "functions": item.get("functions", []),
                "dependencies": item.get("dependencies", {}),
            }

        results = list(merged.values())

        results.sort(
            key=lambda item: (
                -item["score"],
                item["file"],
            )
        )

        return results[:max_results]
