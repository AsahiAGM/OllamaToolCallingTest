from .definitions import ToolSpec
from .request_reader import read_request


TOOL_REGISTRY = {
    "read_request": ToolSpec(
        name="read_request",
        description="Read the content field from the project's request.json file.",
        parameters={
            "type": "object",
            "properties": {}
        },
        handler=read_request
    )
}


def get_tool_definitions() -> list[dict]:
    return [
        spec.to_ollama_definition()
        for spec in TOOL_REGISTRY.values()
    ]