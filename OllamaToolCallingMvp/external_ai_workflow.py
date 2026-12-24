from external_ai_client import ExternalAIClient
from tools.request_reader import read_request
from tools.registry import get_tool_definitions
from tools.tool_loop import run_tool_call_loop

from tool_call import (
    MAX_TOOL_ROUNDS,
    configure_console_output,
    send_chat_request,
)


def main():
    configure_console_output()

    original_request = read_request()

    print("\n=== External AI Communication ===")

    with ExternalAIClient() as client:
        send_result = client.send_prompt(original_request)

        if not send_result:
            raise RuntimeError("External AI prompt sending failed.")

        print("\n外部AIへのプロンプト送信が完了しました。")
        print("ブラウザーで外部AIの回答を確認してください。")
        print("回答をUTF-8テキストファイルとして保存してください。")

        response_file_path = input(
            "\n回答ファイルの絶対パスを入力してください: "
        ).strip().strip('"')

        external_response = client.read_response(response_file_path)

    print("\n=== External AI Response Loaded ===")

    combined_request = (
        "以下はユーザーの元の依頼です。\n\n"
        f"{original_request}\n\n"
        "以下は外部AIから取得した回答です。\n\n"
        f"{external_response}\n\n"
        "外部AIの回答を踏まえて、元の依頼を実行してください。"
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
