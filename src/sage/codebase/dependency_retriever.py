
from pathlib import PurePosixPath


class DependencyRetriever:

    def __init__(self):
        pass

    def _normalize_path(self, path: str) -> str:
        return str(path).replace("\\", "/")

    def _build_module_index(self, files: dict) -> dict:

        module_index = {}

        for relative_path in files:

            normalized = self._normalize_path(relative_path)
            path = PurePosixPath(normalized)

            if path.suffix != ".py":
                continue

            parts = list(path.with_suffix("").parts)

            if parts[-1] == "__init__":
                parts = parts[:-1]

            # Generate module aliases from path suffixes.
            for index in range(len(parts)):

                module_name = ".".join(parts[index:])

                if module_name:
                    module_index.setdefault(
                        module_name,
                        relative_path,
                    )

        return module_index

    def _get_file_modules(
        self,
        relative_path: str,
        module_index: dict,
    ) -> set:

        normalized = self._normalize_path(relative_path)

        return {
            module_name
            for module_name, file_path in module_index.items()
            if file_path == relative_path
            or self._normalize_path(file_path) == normalized
        }

    def retrieve_related(
        self,
        codebase_context: dict,
        seed_results: list,
        max_results: int = 10,
        include_dependencies: bool = True,
        include_dependents: bool = True,
    ) -> list:

        if not isinstance(codebase_context, dict):
            raise ValueError("Codebase context must be a dictionary.")

        if not isinstance(seed_results, list):
            raise ValueError("Seed results must be a list.")

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or max_results < 1
        ):
            raise ValueError("max_results must be a positive integer.")

        files = codebase_context.get("files")

        if not isinstance(files, dict):
            raise ValueError("Codebase context has no valid files index.")

        module_index = self._build_module_index(files)

        # Map every internal module to the files importing it.
        reverse_dependencies = {}

        for relative_path, details in files.items():

            dependencies = details.get("dependencies", {})

            internal_modules = dependencies.get("internal", [])

            for module_name in internal_modules:

                reverse_dependencies.setdefault(
                    module_name,
                    set(),
                ).add(relative_path)

        related = {}
        seed_paths = set()

        for seed in seed_results:

            seed_path = seed.get("file")

            if seed_path not in files:
                continue

            seed_paths.add(seed_path)

            details = files[seed_path]

            seed_modules = self._get_file_modules(
                seed_path,
                module_index,
            )

            internal_dependencies = (
                details.get("dependencies", {}).get("internal", [])
            )

            # Find files this seed depends on.
            if include_dependencies:

                for module_name in internal_dependencies:

                    target_path = module_index.get(module_name)

                    if not target_path or target_path == seed_path:
                        continue

                    related.setdefault(target_path, set()).add(
                        f"dependency_of:{seed_path}"
                    )

            # Find files that depend on this seed.
            if include_dependents:

                for module_name in seed_modules:

                    dependent_paths = reverse_dependencies.get(
                        module_name,
                        set(),
                    )

                    for dependent_path in dependent_paths:

                        if dependent_path == seed_path:
                            continue

                        related.setdefault(
                            dependent_path,
                            set(),
                        ).add(f"dependent_of:{seed_path}")

        results = []

        for relative_path, relationships in related.items():

            if relative_path in seed_paths:
                continue

            details = files[relative_path]

            results.append({
                "file": relative_path,
                "relationship": sorted(relationships),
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
                -len(item["relationship"]),
                item["file"],
            )
        )

        return results[:max_results]
