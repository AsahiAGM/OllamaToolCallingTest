
import difflib
import os
import subprocess
from pathlib import Path

from .file_reader import get_workspace_root


MAX_DIFF_LENGTH = 20_000
GIT_TIMEOUT_SECONDS = 10


def _run_git(
    arguments: list[str],
    cwd: Path
) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=GIT_TIMEOUT_SECONDS,
        check=False
    )


def _get_git_root(workspace_root: Path) -> Path:
    result = _run_git(
        ["rev-parse", "--show-toplevel"],
        workspace_root
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip() or "Git repository was not found."
        )

    return Path(result.stdout.strip()).resolve(strict=True)


def _get_untracked_files(workspace_root: Path) -> list[str]:
    result = _run_git(
        [
            "ls-files",
            "--others",
            "--exclude-standard",
            "-z",
            "--",
            "."
        ],
        workspace_root
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip() or "Failed to list untracked files."
        )

    return [
        path
        for path in result.stdout.split("\0")
        if path
    ]


def _format_untracked_file(
    workspace_root: Path,
    relative_path: str
) -> str | None:
    target = workspace_root / relative_path

    # Do not follow a symbolic link as the file itself.
    if target.is_symlink():
        return None

    try:
        resolved_target = target.resolve(strict=True)
    except (FileNotFoundError, OSError):
        return None

    # Reject paths that resolve outside the workspace.
    if not resolved_target.is_relative_to(workspace_root):
        return None

    if not resolved_target.is_file():
        return None

    content_bytes = resolved_target.read_bytes()
    display_path = relative_path.replace("\\", "/")

    # Binary files are reported, but their contents are not emitted.
    if b"\x00" in content_bytes:
        return f"Binary file (untracked): {display_path}\n"

    try:
        content = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return f"Binary file (untracked): {display_path}\n"

    if not content:
        return f"New empty file: {display_path}\n"

    diff_lines = list(
        difflib.unified_diff(
            [],
            content.splitlines(keepends=True),
            fromfile="/dev/null",
            tofile=f"b/{display_path}",
            lineterm="\n"
        )
    )

    if not diff_lines:
        return f"New file: {display_path}\n"

    return "".join(diff_lines)


def _truncate_output(content: str) -> str:
    if len(content) <= MAX_DIFF_LENGTH:
        return content

    marker = "\n...[diff output truncated at 20,000 characters]"
    return content[:MAX_DIFF_LENGTH - len(marker)] + marker


def git_diff() -> str:
    try:
        workspace_root = get_workspace_root().resolve(strict=True)

        if not workspace_root.is_dir():
            return "Error: Workspace root is not a directory."

        git_root = _get_git_root(workspace_root)

        # The workspace must be inside the Git repository.
        if not workspace_root.is_relative_to(git_root):
            return "Error: Workspace root is outside the Git repository."

        # Verify that HEAD exists before requesting the diff.
        head_result = _run_git(
            ["rev-parse", "--verify", "HEAD"],
            workspace_root
        )

        if head_result.returncode != 0:
            return (
                "Error: Git repository has no valid HEAD commit. "
                "Create an initial commit before requesting a diff."
            )

        # Running from the workspace with "." limits the diff to
        # the workspace, including when it is a nested directory.
        diff_result = _run_git(
            [
                "diff",
                "--no-ext-diff",
                "--no-textconv",
                "--no-color",
                "HEAD",
                "--",
                "."
            ],
            workspace_root
        )

        if diff_result.returncode != 0:
            return (
                "Error: git diff failed. "
                f"{diff_result.stderr.strip()}"
            )

        output_parts = []

        if diff_result.stdout:
            output_parts.append(diff_result.stdout)

        untracked_files = _get_untracked_files(workspace_root)

        for relative_path in untracked_files:
            untracked_diff = _format_untracked_file(
                workspace_root,
                relative_path
            )

            if untracked_diff:
                output_parts.append(untracked_diff)

        output = "".join(output_parts)

        if not output:
            return "No changes detected."

        return _truncate_output(output)

    except FileNotFoundError:
        return "Error: Git executable was not found."

    except subprocess.TimeoutExpired:
        return (
            "Error: Git command timed out "
            f"after {GIT_TIMEOUT_SECONDS} seconds."
        )

    except (OSError, RuntimeError, ValueError) as error:
        return f"Error: {error}"
