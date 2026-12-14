from .definitions import ToolSpec
from .request_reader import read_request, get_request_title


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
    )
}

def get_tool_definitions() -> list[dict]:
    return [
        spec.to_ollama_definition()
        for spec in TOOL_REGISTRY.values()
    ]