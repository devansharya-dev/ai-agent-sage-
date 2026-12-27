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

        self.tools[name] = {
            "description": description,
            "function": function
        }

    def list_tools(self) -> list[dict]:
        return [
            {
                "name": name,
                "description": tool["description"]
            }
            for name, tool in self.tools.items()
        ]

    def execute(self, name: str, **kwargs) -> Any:
        if name not in self.tools:
            raise ValueError(f"Unknown tool: {name}")

        return self.tools[name]["function"](**kwargs)