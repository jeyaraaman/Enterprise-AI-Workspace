
import inspect
from typing import Any, Callable


class ToolRegistry:
    """
    Central registry for tools available to the AI agent.
    """

    def __init__(self):
        self._tools: dict[str, dict[str, Any]] = {}

    def register(
        self,
        name: str,
        description: str,
        function: Callable,
    ) -> None:

        if not name or not name.strip():
            raise ValueError("Tool name cannot be empty.")

        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")

        if not callable(function):
            raise ValueError("Tool function must be callable.")

        self._tools[name] = {
            "description": description,
            "function": function,
            "signature": inspect.signature(function),
        }

    def get_tool(self, name: str) -> dict[str, Any] | None:
        return self._tools.get(name)

    def list_tools(self) -> list[dict[str, Any]]:
        tools = []

        for name, tool in self._tools.items():
            parameters = []

            for parameter in tool["signature"].parameters.values():

                if parameter.kind in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.VAR_KEYWORD,
                ):
                    continue

                required = (
                    parameter.default is inspect.Parameter.empty
                )

                annotation = parameter.annotation

                if annotation is inspect.Parameter.empty:
                    parameter_type = "any"
                elif isinstance(annotation, type):
                    parameter_type = annotation.__name__
                else:
                    parameter_type = str(annotation)

                item = {
                    "name": parameter.name,
                    "type": parameter_type,
                    "required": required,
                }

                if not required:
                    item["default"] = parameter.default

                parameters.append(item)

            tools.append({
                "name": name,
                "description": tool["description"],
                "parameters": parameters,
            })

        return tools

    def execute(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:

        tool = self.get_tool(name)

        if tool is None:
            raise ValueError(f"Unknown tool: {name}")

        if arguments is None:
            arguments = {}

        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a dictionary.")

        try:
            tool["signature"].bind(**arguments)
        except TypeError as error:
            raise ValueError(
                f"Invalid arguments for tool '{name}': {error}"
            ) from error

        return tool["function"](**arguments)

    def get_tool_descriptions(self) -> str:
        return "\n".join(
            [
                f"- {tool['name']}: {tool['description']}"
                for tool in self.list_tools()
            ]
        )
