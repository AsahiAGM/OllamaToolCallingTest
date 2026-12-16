
import unittest
from unittest.mock import patch

from tools.dispatcher import execute_tool_call
from tools.registry import TOOL_REGISTRY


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

    
    @patch("tools.dispatcher.TOOL_REGISTRY")
    def test_handler_execution_error_returns_tool_error(self, mock_registry):
        mock_spec = mock_registry.get.return_value
        mock_spec.handler.side_effect = ValueError("File not found.")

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
            "content": "Error: File not found."
        })

    @patch("tools.dispatcher.TOOL_REGISTRY")
    def test_unexpected_handler_error_is_propagated(self, mock_registry):
        mock_spec = mock_registry.get.return_value
        mock_spec.handler.side_effect = KeyError("unexpected")

        tool_call = {
            "function": {
                "name": "test_tool",
                "arguments": {}
            }
        }

        with self.assertRaises(KeyError):
            execute_tool_call(tool_call)

class TestToolSchema(unittest.TestCase):

    def test_all_tools_use_object_parameters(self):
        for spec in TOOL_REGISTRY.values():
            with self.subTest(tool=spec.name):
                self.assertEqual(
                    spec.parameters.get("type"),
                    "object"
                )

    def test_all_tools_reject_additional_properties(self):
        for spec in TOOL_REGISTRY.values():
            with self.subTest(tool=spec.name):
                self.assertIs(
                    spec.parameters.get("additionalProperties"),
                    False
                )

if __name__ == "__main__":
    unittest.main()
