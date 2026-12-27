
import inspect
from typing import Callable, Any


class ToolRegistry:

    VALID_PERMISSIONS = {
        "read",
        "write",
        "execute"
    }

    APPROVAL_REQUIRED = {
        "write",
        "execute"
    }

    def __init__(
        self,
        allowed_permissions=None,
        approval_manager=None
    ):

        self.tools = {}

        self.allowed_permissions = (
            set(allowed_permissions)
            if allowed_permissions is not None
            else {"read"}
        )

        self.approval_manager = approval_manager

        invalid = self.allowed_permissions - self.VALID_PERMISSIONS

        if invalid:
            raise ValueError(f"Invalid permissions: {invalid}")

    def register(
        self,
        name: str,
        description: str,
        function: Callable,
        permission: str = "read"
    ):

        if name in self.tools:
            raise ValueError(f"Tool already registered: {name}")

        if not callable(function):
            raise TypeError("Tool function must be callable.")

        if permission not in self.VALID_PERMISSIONS:
            raise ValueError(f"Invalid permission: {permission}")

        self.tools[name] = {
            "description": description,
            "function": function,
            "permission": permission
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
                "permission": tool["permission"],
                "approval_required": (
                    tool["permission"] in self.APPROVAL_REQUIRED
                ),
                "parameters": parameters
            })

        return available_tools

    def validate(self, name: str, arguments: dict):

        if name not in self.tools:
            raise ValueError(f"Unknown tool: {name}")

        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a dictionary.")

        required_permission = self.tools[name]["permission"]

        if required_permission not in self.allowed_permissions:
            raise PermissionError(
                f"Permission denied: '{required_permission}' "
                f"access is not granted for tool '{name}'."
            )

        function = self.tools[name]["function"]
        signature = inspect.signature(function)

        try:
            signature.bind(**arguments)

        except TypeError as error:
            raise ValueError(
                f"Invalid arguments for tool '{name}': {error}"
            ) from error

    def grant_permission(self, permission: str):

        if permission not in self.VALID_PERMISSIONS:
            raise ValueError(f"Invalid permission: {permission}")

        self.allowed_permissions.add(permission)

    def execute(self, name: str, **kwargs) -> Any:

        self.validate(name, kwargs)

        tool = self.tools[name]
        permission = tool["permission"]

        if permission in self.APPROVAL_REQUIRED:

            if self.approval_manager is None:
                raise PermissionError(
                    "Approval Manager is not configured."
                )

            approved = self.approval_manager.request_approval(
                tool_name=name,
                arguments=kwargs
            )

            if not approved:
                raise PermissionError(
                    f"Human approval rejected for tool '{name}'."
                )

        return tool["function"](**kwargs)
