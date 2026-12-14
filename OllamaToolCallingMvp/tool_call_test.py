import json
from urllib.request import Request, urlopen

from tools.dispatcher import execute_tool_call
from tools.registry import get_tool_definitions


url = "http://localhost:11434/api/chat"

messages = [
    {
        "role": "user",
        "content": "request.jsonのcontentを取得してください。read_requestを使用してください。"
    }
]

payload = {
    "model": "qwen3.5:9b",
    "messages": messages,
    "tools": get_tool_definitions(),
    "stream": False
}


# Initial request
request = Request(
    url,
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

messages.append(message)


# Tool execution
print("=== Tool Execution ===")

for tool_call in tool_calls:
    tool_message = execute_tool_call(tool_call)

    print(f"Tool requested: {tool_message['tool_name']}")
    print(f"Tool result: {tool_message['content']}")

    messages.append(tool_message)


# Final request
payload["messages"] = messages

request = Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urlopen(request, timeout=300) as response:
    response_data = json.loads(
        response.read().decode("utf-8")
    )


print("\n=== Final Response ===")
print(response_data["message"]["content"])