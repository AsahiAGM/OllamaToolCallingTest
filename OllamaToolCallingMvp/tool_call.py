
import json
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tools.registry import get_tool_definitions
from tools.tool_loop import run_tool_call_loop
from tools.request_reader import read_request

from pathlib import Path


URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"
MAX_TOOL_ROUNDS = 15

def configure_console_output():
    """
    コンソール出力時に、現在の文字コードで表現できない
    Unicode文字が原因となるUnicodeEncodeErrorを防止する。
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)

        if callable(reconfigure):
            reconfigure(errors="backslashreplace")



def send_chat_request(messages, tools):
    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "stream": False,
        "options": {
            "num_ctx": 16384
        }
    }

    request = Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=300) as response:
            response_data = json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as error:
        print("\n=== Ollama HTTP Error ===")
        print(f"Status Code: {error.code}")
        print(error.read().decode("utf-8", errors="replace"))
        raise

    print("\n=== Raw Ollama Response ===")
    print(json.dumps(response_data, indent=2, ensure_ascii=False))

    return response_data["message"]


def main():
    configure_console_output()

    from tools.file_reader import get_workspace_root

    workspace_root = get_workspace_root()

    print("=== Workspace Information ===")
    print(f"Current Directory: {Path.cwd().resolve()}")
    print(f"Workspace Root: {workspace_root}")

    messages = [
        {
            "role": "user",
            "content": read_request()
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
