
import os
from pathlib import Path, PureWindowsPath
from typing import Optional

def get_workspace_root() -> Path:
    """
    Returns the workspace root directory as a Path object.

    これがOCAが開発対象にするワーキングディレクトリを決定するための関数なので、機能モジュールの1つであるfile_reader.pyの中にあるのはおかしい。
    実質エントリーポイントであるtool_call.pyに移動させ、このファイルにこの関数をimportさせるべき
    """
    configured_root = os.environ.get("TOOL_WORKSPACE_ROOT")

    if configured_root:
        root = Path(configured_root).expanduser().resolve(strict=True)

        if not root.is_dir():
            raise NotADirectoryError(
                f"Workspace root is not a directory: {root}"
            )

        return root

    # file_reader.py:
    # OllamaToolCallingMvp/tools/file_reader.py
    # その2階層上を Workspace Root とする
    return Path(__file__).resolve().parent.parent

def resolve_workspace_file(file_path: str) -> Path:
    if not isinstance(file_path, str) or not file_path.strip():
        raise ValueError("file_path must be a non-empty string.")

    relative_path = Path(file_path)
    windows_path = PureWindowsPath(file_path)

    if relative_path.is_absolute() or windows_path.is_absolute():
        raise ValueError("Absolute paths are not allowed.")

    if (
        relative_path.is_absolute()
        or Path(file_path).is_absolute()
        or file_path.startswith("/")
        or file_path.startswith("\\")
    ):
        raise ValueError("Absolute paths are not allowed.")

    root = get_workspace_root()
    target = (root / relative_path).resolve(strict=True)

    if not target.is_relative_to(root):
        raise ValueError("File path is outside the workspace.")

    if not target.is_file():
        raise ValueError("Target is not a file.")

    return target


def read_file_lines(
    file_path: str,
    start_line: int,
    end_line: Optional[int] = None
) -> str:
    if (
        isinstance(start_line, bool)
        or not isinstance(start_line, int)
        or start_line < 1
    ):
        raise ValueError("start_line must be an integer greater than 0.")

    if end_line is not None:
        if (
            isinstance(end_line, bool)
            or not isinstance(end_line, int)
            or end_line < start_line
        ):
            raise ValueError("end_line must be >= start_line.")

    target = resolve_workspace_file(file_path)
    content = target.read_text(encoding="utf-8")
    lines = content.splitlines()

    total_lines = len(lines)

    # An empty file permits only start_line=1.
    # For non-empty files, start_line must not exceed total_lines.
    if start_line > max(total_lines, 1):
        raise ValueError(
            f"Requested start_line {start_line}, "
            f"but file has {total_lines} lines."
        )

    if end_line is not None:
        if end_line > total_lines:
            raise ValueError(
                f"Requested end_line {end_line}, "
                f"but file has {total_lines} lines."
            )

        selected_lines = lines[start_line - 1:end_line]
    else:
        selected_lines = lines[start_line - 1:]

    numbered_lines = "\n".join(
        f"{line_number}: {line}"
        for line_number, line in enumerate(
            selected_lines,
            start=start_line
        )
    )

    return f"Total lines: {total_lines}\n{numbered_lines}"
