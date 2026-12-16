
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from tools.registry import get_tool_definitions
from tools.tool_loop import run_tool_call_loop


URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"
MAX_TOOL_ROUNDS = 5

INITIAL_CONTENT = "alpha\nbeta\ngamma\ndelta\n"
EXPECTED_CONTENT = "alpha\nnew_beta\nnew_gamma\ndelta\n"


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


def run_git(arguments, cwd):
    result = subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Git command failed: {arguments}\n"
            f"{result.stderr}"
        )

    return result.stdout.strip()


def initialize_workspace(workspace):
    workspace.mkdir(parents=True, exist_ok=True)

    run_git(["init"], workspace)
    run_git(["config", "user.name", "Integration Test"], workspace)
    run_git(
        ["config", "user.email", "integration-test@example.com"],
        workspace
    )

    sample_file = workspace / "sample.txt"
    sample_file.write_text(
        INITIAL_CONTENT,
        encoding="utf-8",
        newline=""
    )

    run_git(["add", "sample.txt"], workspace)
    run_git(["commit", "-m", "Initial test commit"], workspace)

    return sample_file


def run_phase(tool_name, prompt):
    print(f"\n=== Testing {tool_name} ===")

    messages = [
        {
            "role": "system",
            "content": (
                "あなたは日本語で応答するアシスタントです。"
                "最終回答、説明、要約は必ず自然な日本語で記述してください。"
                "中国語など、他の言語で回答してはいけません。"
                "ただし、コード、ファイル内容、コマンド、"
                "API名、Tool名などは原文を維持してください。"
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    final_message, execution_log = run_tool_call_loop(
        messages=messages,
        tools=get_tool_definitions(),
        send_chat_request=send_chat_request,
        max_tool_rounds=MAX_TOOL_ROUNDS
    )

    executed_tools = []

    for round_number, tool_message in execution_log:
        executed_tools.append(tool_message["tool_name"])

        print(f"Round: {round_number}")
        print(f"Tool: {tool_message['tool_name']}")
        print(f"Result: {tool_message['content']}")

        if tool_message["content"].startswith("Error:"):
            raise RuntimeError(
                f"{tool_name} returned an error: "
                f"{tool_message['content']}"
            )

    if executed_tools != [tool_name]:
        raise AssertionError(
            f"Expected only {tool_name}, "
            f"but executed: {executed_tools}"
        )

    print("Final response:")
    print(final_message.get("content", ""))

    return execution_log


def main():
    project_root = Path(__file__).resolve().parent
    workspace_parent = project_root / "temporaryWorkspace"

    previous_workspace = os.environ.get("TOOL_WORKSPACE_ROOT")

    try:
        with TemporaryDirectory(
            prefix="integration_",
            dir=workspace_parent
        ) as temporary_directory:

            workspace = Path(temporary_directory)
            sample_file = initialize_workspace(workspace)

            os.environ["TOOL_WORKSPACE_ROOT"] = str(workspace)

            print(f"Workspace: {workspace}")

            # 1. Replace
            run_phase(
                "replace_file_lines",
                "sample.txtの2行目から3行目を置換してください。"
                "置換後のテキストは new_beta と new_gamma の2行です。"
                "replace_file_linesだけを1回呼び出してください。"
                "引数は file_path='sample.txt', start_line=2, "
                "end_line=3, replace_text='new_beta\\nnew_gamma' "
                "としてください。"
            )

            actual_content = sample_file.read_text(
                encoding="utf-8"
            )

            if actual_content != EXPECTED_CONTENT:
                raise AssertionError(
                    "File content mismatch after replace.\n"
                    f"Expected:\n{EXPECTED_CONTENT}\n"
                    f"Actual:\n{actual_content}"
                )

            print("File content verification: OK")

            # 2. Git diff
            diff_log = run_phase(
                "git_diff",
                "Workspace内の変更差分を取得してください。"
                "git_diffだけを1回呼び出してください。"
            )

            diff_content = diff_log[0][1]["content"]

            if "-beta" not in diff_content:
                raise AssertionError("Expected deleted line was not found.")

            if "+new_beta" not in diff_content:
                raise AssertionError("Expected added line was not found.")

            print("Git diff verification: OK")

            # 3. Git add
            run_phase(
                "git_add",
                "sample.txtだけをGitのStage対象にしてください。"
                "git_addだけを1回呼び出してください。"
                "file_pathsは ['sample.txt'] としてください。"
            )

            staged_files = run_git(
                ["diff", "--cached", "--name-only"],
                workspace
            )

            if staged_files != "sample.txt":
                raise AssertionError(
                    f"Unexpected staged files: {staged_files}"
                )

            print("Git add verification: OK")

            # 4. Git commit
            run_phase(
                "git_commit",
                "Stage済みの変更をCommitしてください。"
                "git_commitだけを1回呼び出してください。"
                "Commit messageは 'Integration test commit' "
                "としてください。"
            )

            commit_hash = run_git(
                ["rev-parse", "--short", "HEAD"],
                workspace
            )

            if not commit_hash:
                raise AssertionError("Commit hash was not found.")

            status = run_git(
                ["status", "--porcelain"],
                workspace
            )

            if status:
                raise AssertionError(
                    f"Working tree is not clean:\n{status}"
                )

            print(f"Commit verification: OK ({commit_hash})")
            print("\n=== ALL INTEGRATION TESTS PASSED ===")

    finally:
        if previous_workspace is None:
            os.environ.pop("TOOL_WORKSPACE_ROOT", None)
        else:
            os.environ["TOOL_WORKSPACE_ROOT"] = previous_workspace


if __name__ == "__main__":
    main()
