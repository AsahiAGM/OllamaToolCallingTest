from .definitions import ToolSpec
from .request_reader import read_request, get_request_title
from .file_reader import read_file_lines
from .file_writer import (
    create_file,
    insert_file_lines,
    delete_file_lines,
    replace_file_lines
)
from .git_tools import git_diff, git_add, git_commit


TOOL_REGISTRY = {
    "create_file": ToolSpec(
        name="create_file",
        description=(
            "Create a new UTF-8 text file inside the workspace. "
            "The parent directory must already exist. "
            "Existing files must never be overwritten. "
            "Absolute paths and paths outside the workspace are rejected. "
            "The content must be non-empty."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "minLength": 1,
                    "description": (
                        "Path relative to the Workspace Root "
                        "(the OllamaToolCallingMvp directory). "
                        "Do not include the OllamaToolCallingMvp/ prefix. "
                        "Do not use absolute paths or '..'."
                    )
                },
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Complete content of the new file."
                }
            },
            "required": [
                "file_path",
                "content"
            ],
            "additionalProperties": False
        },
        handler=create_file
    ),

    "read_request": ToolSpec(
        name="read_request",
        description="Read the content field from the project's request.json file.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        },
        handler=read_request
    ),

    "get_request_title": ToolSpec(
        name="get_request_title",
        description="Read the title field from the project's request.json file.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        },
        handler=get_request_title
    ),


    "read_file_lines": ToolSpec(
        name="read_file_lines",
        description=(
            "Read lines from a UTF-8 text file inside the workspace. "
            "Line numbers start at 1. The start_line is required. "
            "The end_line is optional; when omitted, read through "
            "the end of the file. When specified, end_line is inclusive. "
            "The result includes the total logical line count."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description":("Path relative to the Workspace Root "
                    "(the OllamaToolCallingMvp directory). "
                    "Do not include the OllamaToolCallingMvp/ prefix. "
                    "Do not use absolute paths or '..'.")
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
                "start_line"
            ],
            "additionalProperties": False
        },
        handler=read_file_lines
    ),

    "insert_file_lines": ToolSpec(
        name="insert_file_lines",
        description=(
            "Insert one or more lines of text immediately before the "
            "specified 1-based line in a UTF-8 text file inside the workspace. "
            "The position may be one greater than the current line count "
            "to append at the end. Existing single-style newline characters "
            "are preserved. If multiple newline styles are present, the file "
            "is normalized to the uniquely most frequent style before editing. "
            "If the highest counts are tied, the operation is rejected "
            "without modifying the file. Files without newline characters "
            "use LF."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description":("Path relative to the Workspace Root "
                    "(the OllamaToolCallingMvp directory). "
                    "Do not include the OllamaToolCallingMvp/ prefix. "
                    "Do not use absolute paths or '..'.")
                },
                "insert_line": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "1-based insertion position; line_count + 1 "
                        "appends at the end."
                    )
                },
                "insert_text": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Text to insert; may contain multiple lines."
                }
            },
            "required": [
                "file_path",
                "insert_line",
                "insert_text"
            ],
            "additionalProperties": False
        },
        handler=insert_file_lines
    ),

    "delete_file_lines": ToolSpec(
        name="delete_file_lines",
        description=(
            "Delete a specified inclusive range of lines from a UTF-8 "
            "text file inside the workspace. Line numbers start at 1. "
            "Existing single-style newline characters are preserved. "
            "If multiple newline styles are present, the file is normalized "
            "to the uniquely most frequent style before editing. "
            "If the highest counts are tied, the operation is rejected "
            "without modifying the file."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description":("Path relative to the Workspace Root "
                    "(the OllamaToolCallingMvp directory). "
                    "Do not include the OllamaToolCallingMvp/ prefix. "
                    "Do not use absolute paths or '..'.")
                },
                "start_line": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "1-based first line to delete."
                },
                "end_line": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "1-based last line to delete, inclusive."
                }
            },
            "required": [
                "file_path",
                "start_line",
                "end_line"
            ],
            "additionalProperties": False
        },
        handler=delete_file_lines
    ),


    "replace_file_lines": ToolSpec(
        name="replace_file_lines",
        description=(
            "Replace an inclusive range of lines in a UTF-8 text file "
            "inside the workspace. The replacement is performed in memory "
            "and written atomically. Existing single-style newline characters "
            "are preserved. If multiple newline styles are present, the file "
            "is normalized to the uniquely most frequent style before editing. "
            "If the highest counts are tied, the operation is rejected "
            "without modifying the file. Files without newline characters "
            "use LF."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description":("Path relative to the Workspace Root "
                    "(the OllamaToolCallingMvp directory). "
                    "Do not include the OllamaToolCallingMvp/ prefix. "
                    "Do not use absolute paths or '..'.")
                },
                "start_line": {
                    "type": "integer",
                    "minimum": 1
                },
                "end_line": {
                    "type": "integer",
                    "minimum": 1
                },
                "replace_text": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Replacement text; may contain multiple lines."
                }
            },
            "required": [
                "file_path",
                "start_line",
                "end_line",
                "replace_text"
            ],
            "additionalProperties": False
        },
        handler=replace_file_lines
    ),

    "git_diff": ToolSpec(
        name="git_diff",
        description=(
            "Show the unified diff between HEAD and the current "
            "working state inside the workspace. Includes staged "
            "changes, unstaged changes, deleted files, and the "
            "contents of untracked files. This tool is read-only "
            "and does not stage or commit changes."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        },
        handler=git_diff
    ),

    "git_add": ToolSpec(
        name="git_add",
        description=(
            "Stage the specified files or directories inside the "
            "workspace. Supports new, modified, and deleted files. "
            "Only the explicitly specified paths are staged."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_paths": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "minItems": 1,
                    "description":(
                        "Path relative to the Workspace Root "
                        "(the OllamaToolCallingMvp directory). "
                        "Do not include the OllamaToolCallingMvp/ prefix. "
                        "Do not use absolute paths or '..'."
                    )
                }
            },
            "required": ["file_paths"],
            "additionalProperties": False
        },
        handler=git_add
    ),

    "git_commit": ToolSpec(
        name="git_commit",
        description=(
            "Create a Git commit from currently staged changes "
            "inside the workspace. Unstaged changes are not included."
        ),
        parameters={
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Commit message."
                }
            },
            "required": ["message"],
            "additionalProperties": False
        },
        handler=git_commit
    )

}

def get_tool_definitions() -> list[dict]:
    return [
        spec.to_ollama_definition()
        for spec in TOOL_REGISTRY.values()
    ]