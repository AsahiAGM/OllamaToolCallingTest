import os
import re
import stat
import tempfile
from pathlib import Path

from .file_reader import resolve_workspace_file


_NEWLINE_PATTERN = re.compile(r"\r\n|\n|\r")


def _detect_newline(content: str) -> str:
    match = _NEWLINE_PATTERN.search(content)
    return match.group(0) if match else os.linesep


def _normalize_insert_text(insert_text: str, newline: str) -> str:
    return _NEWLINE_PATTERN.sub(newline, insert_text)


def _atomic_write(target: Path, content: str) -> None:
    encoded = content.encode("utf-8")
    original_mode = stat.S_IMODE(target.stat().st_mode)
    temporary_path = None

    try:
        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent
        )
        temporary_path = Path(temporary_name)

        with os.fdopen(file_descriptor, "wb") as temporary_file:
            temporary_file.write(encoded)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.chmod(temporary_path, original_mode)
        os.replace(temporary_path, target)
        temporary_path = None

    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass


def insert_file_lines(
    file_path: str,
    insert_line: int,
    insert_text: str
) -> str:
    if (
        isinstance(insert_line, bool)
        or not isinstance(insert_line, int)
        or insert_line < 1
    ):
        raise ValueError("insert_line must be an integer greater than 0.")

    if not isinstance(insert_text, str):
        raise TypeError("insert_text must be a string.")

    if not insert_text:
        raise ValueError("insert_text must not be empty.")

    if "\x00" in insert_text:
        raise ValueError("insert_text must not contain NUL characters.")

    target = resolve_workspace_file(file_path)

    # Read bytes to avoid universal-newline conversion (e.g. CRLF -> LF).
    original_bytes = target.read_bytes()
    try:
        original_content = original_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Target file must contain valid UTF-8 text.") from error

    # keepends=True preserves each existing line terminator.
    lines = original_content.splitlines(keepends=True)

    # An empty file has zero lines. A trailing newline does not create
    # an additional logical line.
    if insert_line > len(lines) + 1:
        raise ValueError(
            f"insert_line must be <= {len(lines) + 1} "
            f"for a file with {len(lines)} lines."
        )

    offset = sum(len(line) for line in lines[:insert_line - 1])
    newline = _detect_newline(original_content)
    normalized_text = _normalize_insert_text(insert_text, newline)

    prefix = original_content[:offset]
    suffix = original_content[offset:]

    # Separate the inserted block from adjacent existing text when needed.
    if prefix and not prefix.endswith(("\n", "\r")):
        normalized_text = newline + normalized_text

    if suffix and not normalized_text.endswith(("\n", "\r")):
        normalized_text += newline
    elif (
        not suffix
        and original_content.endswith(("\n", "\r"))
        and not normalized_text.endswith(("\n", "\r"))
    ):
        # Preserve the existing trailing-newline convention when appending.
        normalized_text += newline

    updated_content = prefix + normalized_text + suffix
    _atomic_write(target, updated_content)

    return (
        f"Inserted text into {file_path} before line {insert_line}."
    )
