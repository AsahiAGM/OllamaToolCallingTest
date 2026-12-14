
import unittest
from unittest.mock import patch

from tools.dispatcher import execute_tool_call


class TestExecuteToolCall(unittest.TestCase):

    @patch("tools.dispatcher.TOOL_REGISTRY")
    def test_execute_registered_tool(self, mock_registry):
        mock_spec = mock_registry.get.return_value
        mock_spec.handler.return_value = "hello, world!!"

        tool_call = {
            "function": {
                "name": "test_tool",
                "arguments": {}
            }
        }

        result = execute_tool_call(tool_call)

        self.assertEqual(result, {
            "role": "tool",
            "tool_name": "test_tool",
            "content": "hello, world!!"
        })

        mock_spec.handler.assert_called_once_with()

    @patch("tools.dispatcher.TOOL_REGISTRY")
    def test_unknown_tool(self, mock_registry):
        mock_registry.get.return_value = None

        tool_call = {
            "function": {
                "name": "unknown_tool",
                "arguments": {}
            }
        }

        with self.assertRaises(ValueError):
            execute_tool_call(tool_call)

    def test_invalid_function_data(self):
        tool_call = {
            "function": "invalid"
        }

        with self.assertRaises(ValueError):
            execute_tool_call(tool_call)

    def test_invalid_function_name(self):
        tool_call = {
            "function": {
                "name": 123,
                "arguments": {}
            }
        }

        with self.assertRaises(ValueError):
            execute_tool_call(tool_call)

    def test_invalid_arguments(self):
        tool_call = {
            "function": {
                "name": "test_tool",
                "arguments": "invalid"
            }
        }

        with self.assertRaises(TypeError):
            execute_tool_call(tool_call)


if __name__ == "__main__":
    unittest.main()
