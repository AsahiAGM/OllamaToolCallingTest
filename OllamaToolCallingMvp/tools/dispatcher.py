
from typing import Any

from .registry import TOOL_REGISTRY


def execute_tool_call(tool_call: dict[str, Any]) -> dict[str, str]:
    function_data = tool_call.get("function")

    if not isinstance(function_data, dict):
        raise ValueError("Invalid function data.")

    function_name = function_data.get("name")
    arguments = function_data.get("arguments", {})

    if not isinstance(function_name, str):
        raise ValueError("Invalid function name.")

    if not isinstance(arguments, dict):
        raise TypeError("Tool arguments must be a dictionary.")

    tool_spec = TOOL_REGISTRY.get(function_name)

    if tool_spec is None:
        raise ValueError(f"Unknown tool: {function_name}")

    try:
        result = tool_spec.handler(**arguments)

    except (OSError, RuntimeError, ValueError) as error:
        return {
            "role": "tool",
            "tool_name": function_name,
            "content": f"Error: {error}"
        }

    if not isinstance(result, str):
        raise TypeError("Tool result must be a string.")

    return {
        "role": "tool",
        "tool_name": function_name,
        "content": result
    }
