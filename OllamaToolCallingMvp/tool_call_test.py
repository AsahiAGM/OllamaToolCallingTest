
import json
from urllib.request import Request, urlopen

from tools.request_reader import read_request


# Tool name -> Python function
available_tools = {
    "read_request": read_request
}


url = "http://localhost:11434/api/chat"

tool_definition = {
    "type": "function",
    "function": {
        "name": "read_request",
        "description": "Read the content field from the project's request.json file.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    }
}

messages = [
    {
        "role": "user",
        "content": "request.jsonのcontentを取得してください。read_requestを使用してください。"
    }
]

payload = {
    "model": "qwen3.5:9b",
    "messages": messages,
    "tools": [tool_definition],
    "stream": False
}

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

# tool_callsが存在する場合、対応するPython関数を呼び出す
print("=== Tool Execution ===")

for tool_call in tool_calls:
    function_name = tool_call["function"]["name"]
    arguments = tool_call["function"]["arguments"]

    print(f"Tool requested: {function_name}")

    tool_function = available_tools.get(function_name)

    if tool_function is None:
        print(f"Unknown tool: {function_name}")
        continue

    result = tool_function(**arguments)

    print(f"Tool result: {result}")

    messages.append({
    "role": "tool",
    "tool_name": function_name,
    "content": result
    })


# 会話履歴再送信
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


