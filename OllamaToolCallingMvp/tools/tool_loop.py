
import logging
from typing import Any, Callable

from .dispatcher import execute_tool_call


logger = logging.getLogger(__name__)


def _get_tool_name(tool_call: Any) -> str:
    """Return the Tool name safely, or 'unknown' for invalid data."""

    if not isinstance(tool_call, dict):
        return "unknown"

    function = tool_call.get("function")

    if not isinstance(function, dict):
        return "unknown"

    name = function.get("name")

    if not isinstance(name, str) or not name:
        return "unknown"

    return name


def run_tool_call_loop(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    send_chat_request: Callable[
        [list[dict[str, Any]], list[dict[str, Any]]],
        dict[str, Any]
    ],
    max_tool_rounds: int = 10
) -> tuple[dict[str, Any], list[tuple[int, dict[str, str]]]]:

    execution_log = []

    for round_number in range(max_tool_rounds + 1):

        # Send request and receive assistant message
        message = send_chat_request(messages, tools)
        tool_calls = message.get("tool_calls", [])

        # Add assistant message to conversation history
        messages.append(message)

        # No Tool Calls: final response
        if not tool_calls:
            return message, execution_log

        # Maximum Tool Calling rounds exceeded
        if round_number == max_tool_rounds:
            raise RuntimeError(
                f"Maximum Tool Calling rounds ({max_tool_rounds}) exceeded."
            )

        # Execute Tool Calls individually
        for tool_call in tool_calls:
            try:
                tool_message = execute_tool_call(tool_call)

            except Exception:
                logger.exception(
                    "Unexpected error while executing Tool Call."
                )

                tool_message = {
                    "role": "tool",
                    "tool_name": _get_tool_name(tool_call),
                    "content": (
                        "Error: An unexpected internal error occurred "
                        "while executing this tool. "
                        "The error has been logged."
                    )
                }

            messages.append(tool_message)
            execution_log.append(
                (round_number + 1, tool_message)
            )

    raise RuntimeError("Tool Calling loop terminated unexpectedly.")
