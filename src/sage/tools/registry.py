
import inspect
from typing import Callable, Any


class ToolRegistry:

    def __init__(self):
        self.tools = {}

    def register(
        self,
        name: str,
        description: str,
        function: Callable
    ):
        if name in self.tools:
            raise ValueError(f"Tool already registered: {name}")

        if not callable(function):
            raise TypeError("Tool function must be callable.")

        self.tools[name] = {
            "description": description,
            "function": function
        }

    def list_tools(self) -> list[dict]:
        available_tools = []

        for name, tool in self.tools.items():
            signature = inspect.signature(tool["function"])

            parameters = [
                {
                    "name": parameter.name,
                    "required": (
                        parameter.default == inspect.Parameter.empty
                    )
                }
                for parameter in signature.parameters.values()
                if parameter.kind in (
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    inspect.Parameter.KEYWORD_ONLY
                )
            ]

            available_tools.append({
                "name": name,
                "description": tool["description"],
                "parameters": parameters
            })

        return available_tools

    def validate(self, name: str, arguments: dict):
        if name not in self.tools:
            raise ValueError(f"Unknown tool: {name}")

        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a dictionary.")

        function = self.tools[name]["function"]
        signature = inspect.signature(function)

        try:
            signature.bind(**arguments)
        except TypeError as error:
            raise ValueError(
                f"Invalid arguments for tool '{name}': {error}"
            ) from error

    def execute(self, name: str, **kwargs) -> Any:
        self.validate(name, kwargs)

        function = self.tools[name]["function"]

        return function(**kwargs)
