
import ast
from pathlib import Path


class CodeParser:

    def parse_file(self, file_path: str) -> dict:

        path = Path(file_path).resolve()

        if not path.is_file():
            raise FileNotFoundError(file_path)

        if path.suffix.lower() != ".py":
            raise ValueError("Only Python files are supported.")

        source = path.read_text(encoding="utf-8")

        tree = ast.parse(
            source,
            filename=str(path),
        )

        imports = []
        import_details = []
        functions = []
        classes = []

        def get_docstring(node):
            return ast.get_docstring(node)

        def get_arguments(node):
            args = node.args

            positional = [
                arg.arg for arg in args.posonlyargs
            ]

            regular = [
                arg.arg for arg in args.args
            ]

            keyword_only = [
                arg.arg for arg in args.kwonlyargs
            ]

            result = {
                "positional_only": positional,
                "regular": regular,
                "keyword_only": keyword_only,
                "vararg": args.vararg.arg if args.vararg else None,
                "kwarg": args.kwarg.arg if args.kwarg else None,
            }

            return result

        def get_decorators(node):
            return [
                ast.unparse(decorator)
                for decorator in node.decorator_list
            ]

        def process_node(node, parent=None):

            # Import statements
            if isinstance(node, ast.Import):

                for alias in node.names:

                    imports.append(alias.name)

                    import_details.append({
                        "type": "import",
                        "module": alias.name,
                        "name": alias.name,
                        "alias": alias.asname,
                        "level": 0,
                        "line": node.lineno,
                    })

            elif isinstance(node, ast.ImportFrom):

                module = node.module or ""

                # Preserve existing dependency analyzer compatibility.
                imports.append(module)

                import_details.append({
                    "type": "from_import",
                    "module": module,
                    "names": [
                        {
                            "name": alias.name,
                            "alias": alias.asname,
                        }
                        for alias in node.names
                    ],
                    "level": node.level,
                    "line": node.lineno,
                })

            # Function definitions
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            ):

                function_info = {
                    "name": node.name,
                    "qualified_name": (
                        f"{parent}.{node.name}"
                        if parent else node.name
                    ),
                    "parent": parent,
                    "line": node.lineno,
                    "end_line": node.end_lineno,
                    "async": isinstance(
                        node,
                        ast.AsyncFunctionDef,
                    ),
                    "arguments": get_arguments(node),
                    "decorators": get_decorators(node),
                    "docstring": get_docstring(node),
                }

                functions.append(function_info)

                current_scope = function_info["qualified_name"]

                # Inspect nested definitions and imports.
                for child in node.body:
                    process_node(child, current_scope)

                return

            # Class definitions
            if isinstance(node, ast.ClassDef):

                class_info = {
                    "name": node.name,
                    "qualified_name": (
                        f"{parent}.{node.name}"
                        if parent else node.name
                    ),
                    "parent": parent,
                    "line": node.lineno,
                    "end_line": node.end_lineno,
                    "bases": [
                        ast.unparse(base)
                        for base in node.bases
                    ],
                    "decorators": get_decorators(node),
                    "docstring": get_docstring(node),
                }

                classes.append(class_info)

                current_scope = class_info["qualified_name"]

                for child in node.body:
                    process_node(child, current_scope)

                return

            # Continue through module-level and other scopes.
            for child in ast.iter_child_nodes(node):
                process_node(child, parent)

        process_node(tree)

        return {
            "file": str(path),
            "imports": sorted(set(imports)),
            "import_details": import_details,
            "functions": functions,
            "classes": classes,
        }
