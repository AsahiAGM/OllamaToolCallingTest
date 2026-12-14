
import json
from urllib.request import Request, urlopen

from tools.registry import get_tool_definitions
from tools.tool_loop import run_tool_call_loop


URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"
MAX_TOOL_ROUNDS = 10


def send_chat_request(messages, tools):
    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "stream": False
    }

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

    return response_data["message"]


def main():
    messages = [
        {
            "role": "user",
            "content": "request.jsonのcontentとtitleを取得してください。read_requestとget_request_titleを両方使用してください。"
        }
    ]

    tools = get_tool_definitions()

    final_message, execution_log = run_tool_call_loop(
        messages=messages,
        tools=tools,
        send_chat_request=send_chat_request,
        max_tool_rounds=MAX_TOOL_ROUNDS
    )

    current_round = None

    for round_number, tool_message in execution_log:
        if current_round != round_number:
            print(f"\n=== Tool Execution (Round {round_number}) ===")
            current_round = round_number

        print(f"Tool requested: {tool_message['tool_name']}")
        print(f"Tool result: {tool_message['content']}")

    print("\n=== Final Response ===")
    print(final_message.get("content", ""))


if __name__ == "__main__":
    main()
