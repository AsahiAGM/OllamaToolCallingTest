
import unittest
from unittest.mock import Mock, patch

from tools.tool_loop import run_tool_call_loop


class TestRunToolCallLoop(unittest.TestCase):

    def test_no_tool_calls(self):
        messages = [{"role": "user", "content": "hello"}]
        tools = []

        final_message = {
            "role": "assistant",
            "content": "Hello!"
        }

        send_chat_request = Mock(return_value=final_message)

        with patch("tools.tool_loop.execute_tool_call") as mock_execute:
            result, execution_log = run_tool_call_loop(
                messages,
                tools,
                send_chat_request
            )

        self.assertEqual(result, final_message)
        self.assertEqual(execution_log, [])
        send_chat_request.assert_called_once()
        mock_execute.assert_not_called()

    def test_multiple_tool_rounds(self):
        messages = [{"role": "user", "content": "test"}]
        tools = []

        response_round_1 = {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "tool_a",
                        "arguments": {}
                    }
                }
            ]
        }

        response_round_2 = {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "tool_b",
                        "arguments": {}
                    }
                }
            ]
        }

        final_message = {
            "role": "assistant",
            "content": "Completed."
        }

        send_chat_request = Mock(
            side_effect=[
                response_round_1,
                response_round_2,
                final_message
            ]
        )

        tool_results = [
            {
                "role": "tool",
                "tool_name": "tool_a",
                "content": "result A"
            },
            {
                "role": "tool",
                "tool_name": "tool_b",
                "content": "result B"
            }
        ]

        with patch(
            "tools.tool_loop.execute_tool_call",
            side_effect=tool_results
        ) as mock_execute:

            result, execution_log = run_tool_call_loop(
                messages,
                tools,
                send_chat_request
            )

        self.assertEqual(result, final_message)
        self.assertEqual(send_chat_request.call_count, 3)
        self.assertEqual(mock_execute.call_count, 2)

        self.assertEqual(
            [round_number for round_number, _ in execution_log],
            [1, 2]
        )

        self.assertEqual(
            [message["role"] for message in messages],
            ["user", "assistant", "tool", "assistant", "tool", "assistant"]
        )

    def test_max_tool_rounds_exceeded(self):
        messages = [{"role": "user", "content": "test"}]
        tools = []

        tool_call_response = {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "tool_a",
                        "arguments": {}
                    }
                }
            ]
        }

        send_chat_request = Mock(
            return_value=tool_call_response
        )

        tool_result = {
            "role": "tool",
            "tool_name": "tool_a",
            "content": "result"
        }

        with patch(
            "tools.tool_loop.execute_tool_call",
            return_value=tool_result
        ) as mock_execute:

            with self.assertRaises(RuntimeError):
                run_tool_call_loop(
                    messages,
                    tools,
                    send_chat_request,
                    max_tool_rounds=1
                )

        self.assertEqual(send_chat_request.call_count, 2)
        mock_execute.assert_called_once()


def test_tool_error_is_returned_to_next_chat_request(self):
    messages = [{"role": "user", "content": "read a file"}]
    tools = []

    tool_call_response = {
        "role": "assistant",
        "tool_calls": [
            {
                "function": {
                    "name": "read_file_lines",
                    "arguments": {}
                }
            }
        ]
    }

    final_message = {
        "role": "assistant",
        "content": "The file was not found."
    }

    tool_error = {
        "role": "tool",
        "tool_name": "read_file_lines",
        "content": "Error: File not found."
    }

    request_histories = []
    responses = iter([tool_call_response, final_message])

    def capture_chat_request(current_messages, current_tools):
        request_histories.append(list(current_messages))
        return next(responses)

    send_chat_request = Mock(side_effect=capture_chat_request)

    with patch(
        "tools.tool_loop.execute_tool_call",
        return_value=tool_error
    ):
        result, execution_log = run_tool_call_loop(
            messages,
            tools,
            send_chat_request
        )

    self.assertEqual(result, final_message)
    self.assertEqual(len(execution_log), 1)
    self.assertEqual(send_chat_request.call_count, 2)

    second_request_messages = request_histories[1]

    self.assertEqual(
        second_request_messages[-1],
        tool_error
    )


if __name__ == "__main__":
    unittest.main()
