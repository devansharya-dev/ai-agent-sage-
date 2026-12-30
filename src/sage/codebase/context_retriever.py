
import re


class ContextRetriever:

    STOP_WORDS = {
        "the", "a", "an", "and", "or", "but",
        "to", "for", "of", "in", "on", "at",
        "is", "are", "was", "were", "be",
        "with", "from", "by", "this", "that",
        "it", "my", "me", "we", "our",
        "fix", "make", "update", "change",
        "please", "want", "need",
    }

    def __init__(self):
        pass

    def _tokenize(self, text: str) -> set:

        if not isinstance(text, str):
            return set()

        # Split camelCase identifiers.
        text = re.sub(
            r"([a-z0-9])([A-Z])",
            r"\1 \2",
            text,
        )

        tokens = re.findall(
            r"[a-zA-Z][a-zA-Z0-9]*",
            text.lower(),
        )

        return {
            token
            for token in tokens
            if token not in self.STOP_WORDS
            and len(token) > 1
        }

    def _build_file_features(self, relative_path: str, details: dict):

        path_tokens = self._tokenize(relative_path)

        symbol_tokens = set()
        import_tokens = set()
        docstring_tokens = set()

        for class_info in details.get("classes", []):

            symbol_tokens.update(
                self._tokenize(
                    class_info.get("qualified_name", "")
                )
            )

            symbol_tokens.update(
                self._tokenize(
                    class_info.get("name", "")
                )
            )

            docstring_tokens.update(
                self._tokenize(
                    class_info.get("docstring") or ""
                )
            )

        for function_info in details.get("functions", []):

            symbol_tokens.update(
                self._tokenize(
                    function_info.get("qualified_name", "")
                )
            )

            symbol_tokens.update(
                self._tokenize(
                    function_info.get("name", "")
                )
            )

            docstring_tokens.update(
                self._tokenize(
                    function_info.get("docstring") or ""
                )
            )

        for module in details.get("imports", []):
            import_tokens.update(self._tokenize(module))

        return {
            "path": path_tokens,
            "symbols": symbol_tokens,
            "imports": import_tokens,
            "docstrings": docstring_tokens,
        }

    def _score_file(self, query_tokens: set, features: dict) -> dict:

        matched_path = query_tokens & features["path"]
        matched_symbols = query_tokens & features["symbols"]
        matched_imports = query_tokens & features["imports"]
        matched_docstrings = query_tokens & features["docstrings"]

        score = (
            len(matched_path) * 4
            + len(matched_symbols) * 3
            + len(matched_imports) * 1
            + len(matched_docstrings) * 1
        )

        matched_terms = (
            matched_path
            | matched_symbols
            | matched_imports
            | matched_docstrings
        )

        return {
            "score": score,
            "matched_terms": sorted(matched_terms),
            "score_breakdown": {
                "path": len(matched_path) * 4,
                "symbols": len(matched_symbols) * 3,
                "imports": len(matched_imports),
                "docstrings": len(matched_docstrings),
            },
        }

    def retrieve(
        self,
        objective: str,
        codebase_context: dict,
        top_k: int = 5,
    ) -> list:

        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Objective cannot be empty.")

        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or top_k < 1
        ):
            raise ValueError("top_k must be a positive integer.")

        if not isinstance(codebase_context, dict):
            raise ValueError("Codebase context must be a dictionary.")

        files = codebase_context.get("files")

        if not isinstance(files, dict):
            raise ValueError("Codebase context has no valid files index.")

        query_tokens = self._tokenize(objective)

        if not query_tokens:
            return []

        results = []

        for relative_path, details in files.items():

            if not isinstance(details, dict):
                continue

            features = self._build_file_features(
                relative_path,
                details,
            )

            ranking = self._score_file(
                query_tokens,
                features,
            )

            if ranking["score"] <= 0:
                continue

            results.append({
                "file": relative_path,
                "score": ranking["score"],
                "matched_terms": ranking["matched_terms"],
                "score_breakdown": ranking["score_breakdown"],
                "classes": [
                    item.get("qualified_name")
                    for item in details.get("classes", [])
                ],
                "functions": [
                    item.get("qualified_name")
                    for item in details.get("functions", [])
                ],
                "dependencies": details.get("dependencies", {}),
            })

        results.sort(
            key=lambda item: (
                -item["score"],
                item["file"],
            )
        )

        return results[:top_k]
