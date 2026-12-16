
import os
import re
import stat
import tempfile
from pathlib import Path, PureWindowsPath

from .file_reader import (
    get_workspace_root,
    resolve_workspace_file,
)

_NEWLINE_PATTERN = re.compile(r"\r\n|\n|\r")
_NEWLINE_NAMES = {
    "\n": "LF",
    "\r\n": "CRLF",
    "\r": "CR",
}



from pathlib import PureWindowsPath

def create_file(file_path: str, content: str) -> str:
    """Create a new UTF-8 file inside the workspace without overwriting."""

    if not isinstance(file_path, str) or not file_path.strip():
        raise ValueError("file_path must be a non-empty string.")

    if "\x00" in file_path:
        raise ValueError("file_path must not contain NUL characters.")

    relative_path = Path(file_path)
    windows_path = PureWindowsPath(file_path)

    if (
        relative_path.is_absolute()
        or windows_path.is_absolute()
        or windows_path.drive
        or file_path.startswith(("/", "\\"))
    ):
        raise ValueError("Absolute paths are not allowed.")

    if not isinstance(content, str):
        raise TypeError("content must be a string.")

    if not content:
        raise ValueError("content must not be empty.")

    if "\x00" in content:
        raise ValueError("content must not contain NUL characters.")

    root = get_workspace_root()
    candidate = root / relative_path
    parent = candidate.parent.resolve(strict=True)

    if not parent.is_dir():
        raise NotADirectoryError(
            f"Parent directory does not exist: {parent}"
        )

    if not parent.is_relative_to(root):
        raise ValueError("File path is outside the workspace.")

    target = parent / candidate.name

    if target.name in ("", ".", ".."):
        raise ValueError("Invalid file name.")

    # Reject existing files, directories, and symlinks.
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"File already exists: {file_path}")

    # Exclusive creation prevents overwriting files created concurrently.
    file = target.open("x", encoding="utf-8", newline="")

    try:
        with file:
            file.write(content)

    except Exception:
        # Only remove the file if exclusive creation succeeded.
        try:
            target.unlink()
        except OSError:
            pass
        raise

    return f"Created file: {file_path}"


def _analyze_and_normalize_newlines(
    content: str
) -> tuple[str, str, bool]:
    """
    Select the dominant newline style and normalize mixed content.

    Returns:
        (selected_newline, normalized_content, normalization_performed)

    Raises:
        ValueError: If multiple newline styles are tied for the highest count.
    """
    matches = _NEWLINE_PATTERN.findall(content)

    counts = {
        "\n": matches.count("\n"),
        "\r\n": matches.count("\r\n"),
        "\r": matches.count("\r"),
    }

    used_styles = [
        newline
        for newline, count in counts.items()
        if count > 0
    ]

    if not used_styles:
        return "\n", content, False

    if len(used_styles) == 1:
        return used_styles[0], content, False

    highest_count = max(counts.values())

    winners = [
        newline
        for newline, count in counts.items()
        if count == highest_count
    ]

    if len(winners) != 1:
        count_description = ", ".join(
            f"{_NEWLINE_NAMES[newline]}={counts[newline]}"
            for newline in counts
            if counts[newline] > 0
        )
        raise ValueError(
            "Cannot normalize mixed newline styles because "
            f"the highest counts are tied ({count_description}). "
            "The original file was not modified."
        )

    selected_newline = winners[0]
    normalized_content = _NEWLINE_PATTERN.sub(
        selected_newline,
        content
    )

    return selected_newline, normalized_content, True


def _normalize_insert_text(
    insert_text: str,
    newline: str
) -> str:
    return _NEWLINE_PATTERN.sub(newline, insert_text)


def _split_lines_keepends(content: str) -> list[str]:
    """Split only on CRLF, LF, and CR while preserving terminators."""
    lines = []
    position = 0

    for match in _NEWLINE_PATTERN.finditer(content):
        lines.append(content[position:match.end()])
        position = match.end()

    if position < len(content):
        lines.append(content[position:])

    return lines


def _insert_text_into_content(
    content: str,
    insert_line: int,
    insert_text: str,
    newline: str
) -> str:
    """Insert text into an already normalized content string."""
    lines = _split_lines_keepends(content)

    if insert_line > len(lines) + 1:
        raise ValueError(
            f"insert_line must be <= {len(lines) + 1} "
            f"for a file with {len(lines)} lines."
        )

    offset = sum(
        len(line)
        for line in lines[:insert_line - 1]
    )

    normalized_text = _normalize_insert_text(
        insert_text,
        newline
    )

    prefix = content[:offset]
    suffix = content[offset:]

    if prefix and not prefix.endswith(("\n", "\r")):
        normalized_text = newline + normalized_text

    if suffix and not normalized_text.endswith(("\n", "\r")):
        normalized_text += newline
    elif (
        not suffix
        and content.endswith(("\n", "\r"))
        and not normalized_text.endswith(("\n", "\r"))
    ):
        normalized_text += newline

    return prefix + normalized_text + suffix


def _validate_line_range(
    start_line: int,
    end_line: int
) -> None:
    if (
        isinstance(start_line, bool)
        or not isinstance(start_line, int)
        or start_line < 1
    ):
        raise ValueError(
            "start_line must be an integer greater than 0."
        )

    if (
        isinstance(end_line, bool)
        or not isinstance(end_line, int)
        or end_line < start_line
    ):
        raise ValueError("end_line must be >= start_line.")


def _read_utf8_file(target: Path) -> tuple[bytes, str]:
    """Read original bytes and decode without newline conversion."""
    original_bytes = target.read_bytes()

    try:
        content = original_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Target file must contain valid UTF-8 text."
        ) from error

    return original_bytes, content


def _normalization_result(
    file_path: str,
    normalized: bool,
    newline: str
) -> str:
    if not normalized:
        return ""

    return (
        f" Automatically normalized mixed newline styles "
        f"to {_NEWLINE_NAMES[newline]}."
    )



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
        raise ValueError(
            "insert_line must be an integer greater than 0."
        )

    if not isinstance(insert_text, str):
        raise TypeError("insert_text must be a string.")

    if not insert_text:
        raise ValueError("insert_text must not be empty.")

    if "\x00" in insert_text:
        raise ValueError(
            "insert_text must not contain NUL characters."
        )

    target = resolve_workspace_file(file_path)
    _, original_content = _read_utf8_file(target)

    newline, normalized_content, normalization_performed = (
        _analyze_and_normalize_newlines(original_content)
    )

    updated_content = _insert_text_into_content(
        normalized_content,
        insert_line,
        insert_text,
        newline
    )

    # A single atomic write means validation or editing failures
    # leave the original bytes untouched.
    _atomic_write(target, updated_content)

    return (
        f"Inserted text into {file_path} "
        f"before line {insert_line}."
        f"{_normalization_result(file_path, normalization_performed, newline)}"
    )


def delete_file_lines(
    file_path: str,
    start_line: int,
    end_line: int
) -> str:
    _validate_line_range(start_line, end_line)

    target = resolve_workspace_file(file_path)
    _, original_content = _read_utf8_file(target)

    if not original_content:
        raise ValueError(
            "Cannot delete lines from an empty file."
        )

    newline, normalized_content, normalization_performed = (
        _analyze_and_normalize_newlines(original_content)
    )

    lines = _split_lines_keepends(normalized_content)
    line_count = len(lines)

    if end_line > line_count:
        raise ValueError(
            f"Requested end_line {end_line}, "
            f"but file has {line_count} lines."
        )

    remaining_lines = (
        lines[:start_line - 1] + lines[end_line:]
    )

    updated_content = "".join(remaining_lines)

    _atomic_write(target, updated_content)

    return (
        f"Deleted lines {start_line}-{end_line} "
        f"from {file_path}."
        f"{_normalization_result(file_path, normalization_performed, newline)}"
    )


def replace_file_lines(
    file_path: str,
    start_line: int,
    end_line: int,
    replace_text: str
) -> str:
    _validate_line_range(start_line, end_line)

    if not isinstance(replace_text, str):
        raise TypeError("replace_text must be a string.")

    if not replace_text:
        raise ValueError("replace_text must not be empty.")

    if "\x00" in replace_text:
        raise ValueError(
            "replace_text must not contain NUL characters."
        )

    target = resolve_workspace_file(file_path)
    _, original_content = _read_utf8_file(target)

    if not original_content:
        raise ValueError(
            "Cannot replace lines in an empty file."
        )

    newline, normalized_content, normalization_performed = (
        _analyze_and_normalize_newlines(original_content)
    )

    lines = _split_lines_keepends(normalized_content)
    line_count = len(lines)

    if end_line > line_count:
        raise ValueError(
            f"Requested end_line {end_line}, "
            f"but file has {line_count} lines."
        )

    remaining_content = "".join(
        lines[:start_line - 1] + lines[end_line:]
    )


    updated_content = _insert_text_into_content(
        remaining_content,
        start_line,
        replace_text,
        newline
    )

    original_has_trailing_newline = original_content.endswith(("\r\n", "\n", "\r"))

    if original_has_trailing_newline:
        if updated_content and not updated_content.endswith(("\r\n", "\n", "\r")):
            updated_content += newline
    elif updated_content.endswith(newline):
        updated_content = updated_content[:-len(newline)]

        _atomic_write(target, updated_content)

    return (
        f"Replaced lines {start_line}-{end_line} "
        f"in {file_path}."
        f"{_normalization_result(file_path, normalization_performed, newline)}"
    )



