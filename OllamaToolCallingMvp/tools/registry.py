from .definitions import ToolSpec
from .request_reader import read_request, get_request_title
from .file_reader import read_file_lines


TOOL_REGISTRY = {
    "read_request": ToolSpec(
        name="read_request",
        description="Read the content field from the project's request.json file.",
        parameters={
            "type": "object",
            "properties": {}
        },
        handler=read_request
    ),

    "get_request_title": ToolSpec(
        name="get_request_title",
        description="Read the title field from the project's request.json file.",
        parameters={
            "type": "object",
            "properties": {}
        },
        handler=get_request_title
    ),

    "read_file_lines": ToolSpec(
        name="read_file_lines",
        description=(
            "Read a specified range of lines from a UTF-8 text file "
            "inside the workspace. Line numbers start at 1 and "
            "the end line is inclusive."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Relative path from the workspace root."
                },
                "start_line": {
                    "type": "integer",
                    "minimum": 1
                },
                "end_line": {
                    "type": "integer",
                    "minimum": 1
                }
            },
            "required": [
                "file_path",
                "start_line",
                "end_line"
            ],
            "additionalProperties": False
        },
        handler=read_file_lines
    ),
}

def get_tool_definitions() -> list[dict]:
    return [
        spec.to_ollama_definition()
        for spec in TOOL_REGISTRY.values()
    ]