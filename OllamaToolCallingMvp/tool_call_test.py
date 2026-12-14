
import json
from urllib.request import Request, urlopen

from tools.dispatcher import execute_tool_call
from tools.registry import get_tool_definitions


URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"
MAX_TOOL_ROUNDS = 10


messages = [
    {
        "role": "user",
        "content": "request.jsonのcontentとtitleを取得してください。read_requestとget_request_titleを両方使用してください。"
    }
]

payload = {
    "model": MODEL,
    "messages": messages,
    "tools": get_tool_definitions(),
    "stream": False
}


# Tool Calling loop
for round_number in range(MAX_TOOL_ROUNDS + 1):

    # Send request
    request = Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urlopen(request, timeout=300) as response:
        response_data = json.loads(
            response.read().decode("utf-8")
        )

    message = response_data["message"]
    tool_calls = message.get("tool_calls", [])

    # Add assistant message to conversation history
    messages.append(message)

    # No Tool Calls: final response
    if not tool_calls:
        print("\n=== Final Response ===")
        print(message.get("content", ""))
        break

    # Maximum Tool Calling rounds exceeded
    if round_number == MAX_TOOL_ROUNDS:
        raise RuntimeError(
            f"Maximum Tool Calling rounds ({MAX_TOOL_ROUNDS}) exceeded."
        )

    # Execute Tool Calls
    print(f"\n=== Tool Execution (Round {round_number + 1}) ===")

    for tool_call in tool_calls:
        tool_message = execute_tool_call(tool_call)

        print(f"Tool requested: {tool_message['tool_name']}")
        print(f"Tool result: {tool_message['content']}")

        messages.append(tool_message)

    # Update conversation history for next request
    payload["messages"] = messages

else:
    raise RuntimeError("Tool Calling loop terminated unexpectedly.")
