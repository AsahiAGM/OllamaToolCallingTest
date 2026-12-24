from pathlib import Path

from external_ai_client import ExternalAIClient
from tools.request_reader import read_request
from tools.registry import get_tool_definitions
from tools.tool_loop import run_tool_call_loop

from tool_call import (
    MAX_TOOL_ROUNDS,
    configure_console_output,
    send_chat_request,
)


BASE_DIR = Path(__file__).resolve().parent
EXTERNAL_AI_PROMPT_PATH = BASE_DIR / "external_ai_prompt.txt"
EXTERNAL_AI_RESPONSE_PATH = BASE_DIR / "external_ai_response.txt"


def main():
    configure_console_output()

    original_request = read_request()

    if not EXTERNAL_AI_PROMPT_PATH.is_file():
        raise FileNotFoundError(
            f"External AI prompt file not found: {EXTERNAL_AI_PROMPT_PATH}"
        )

    external_ai_prompt = EXTERNAL_AI_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    if not external_ai_prompt.strip():
        raise ValueError("External AI prompt file is empty.")

    print("\n=== External AI Communication ===")

    with ExternalAIClient() as client:
        send_result = client.send_prompt(external_ai_prompt)

        if not send_result:
            raise RuntimeError("External AI prompt sending failed.")

        print("\n外部 AI へのプロンプト送信が完了しました。")
        print("ブラウザーで外部 AI の回答を確認してください。")
        print(
            "回答を UTF-8 テキストファイルとして以下の場所に保存してください。"
        )
        print(EXTERNAL_AI_RESPONSE_PATH)

        input("\n回答を保存したら Enter を押してください: ")

        external_response = client.read_response(
            EXTERNAL_AI_RESPONSE_PATH
        )

    print("\n=== External AI Response Loaded ===")

    combined_request = (
        "以下はユーザーの元の依頼です。\n\n"
        f"{original_request}\n\n"
        "以下は外部 AI から取得した回答です。\n\n"
        f"{external_response}\n\n"
        "外部 AI の回答を踏まえて、元の依頼を実行してください。"
    )

    messages = [
        {
            "role": "user",
            "content": combined_request,
        }
    ]

    tools = get_tool_definitions()

    final_message, execution_log = run_tool_call_loop(
        messages=messages,
        tools=tools,
        send_chat_request=send_chat_request,
        max_tool_rounds=MAX_TOOL_ROUNDS,
    )

    current_round = None

    for round_number, tool_message in execution_log:
        if current_round != round_number:
            print(
                f"\n=== Tool Execution (Round {round_number}) ==="
            )
            current_round = round_number

        print(f"Tool requested: {tool_message['tool_name']}")
        print(f"Tool result: {tool_message['content']}")

    print("\n=== Final Response ===")
    print(final_message.get("content", ""))


if __name__ == "__main__":
    main()
