import os
import re
import stat
import tempfile
from pathlib import Path

from .file_reader import (
    get_workspace_root,
    resolve_workspace_file,
)

_NEWLINE_PATTERN = re.compile(r"\r\n|\n|\r")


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



def _detect_newline(content: str) -> str:
    newline_types = set(_NEWLINE_PATTERN.findall(content))

    if len(newline_types) > 1:
        detected = ", ".join(
            repr(newline)
            for newline in sorted(newline_types)
        )
        raise ValueError(
            "Mixed newline characters detected "
            f"({detected}). Normalize the file to a single "
            "newline style (LF, CRLF, or CR) before modifying it."
        )

    # Empty files use LF as the platform-independent default.
    return next(iter(newline_types), "\n")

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
    insert_text: str,
    *,
    _newline_override: str | None = None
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
    newline = (
        _newline_override
        if _newline_override is not None
        else _detect_newline(original_content)
    )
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

def delete_file_lines(
    file_path: str,
    start_line: int,
    end_line: int
) -> str:
    if (
        isinstance(start_line, bool)
        or not isinstance(start_line, int)
        or start_line < 1
    ):
        raise ValueError("start_line must be an integer greater than 0.")

    if (
        isinstance(end_line, bool)
        or not isinstance(end_line, int)
        or end_line < start_line
    ):
        raise ValueError("end_line must be >= start_line.")

    target = resolve_workspace_file(file_path)

    original_bytes = target.read_bytes()

    try:
        original_content = original_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Target file must contain valid UTF-8 text."
        ) from error

    # Detect all newline types.
    _detect_newline(original_content)

    if not original_content:
        raise ValueError("Cannot delete lines from an empty file.")

    # Split into lines while retaining each original line terminator.
    lines = []
    position = 0

    for match in _NEWLINE_PATTERN.finditer(original_content):
        lines.append(original_content[position:match.end()])
        position = match.end()

    # Add the final line only when it contains text.
    # A trailing newline does not create another logical line.
    if position < len(original_content):
        lines.append(original_content[position:])

    line_count = len(lines)

    if end_line > line_count:
        raise ValueError(
            f"Requested end_line {end_line}, "
            f"but file has {line_count} lines."
        )

    # Delete the requested 1-based inclusive range.
    remaining_lines = (
        lines[:start_line - 1] + lines[end_line:]
    )

    updated_content = "".join(remaining_lines)

    # Preserve the original trailing-newline convention.
    original_has_trailing_newline = original_content.endswith(
        ("\r\n", "\n", "\r")
    )

    if (
        remaining_lines
        and not original_has_trailing_newline
        and updated_content.endswith(("\r\n", "\n", "\r"))
    ):
        updated_content = re.sub(
            r"(\r\n|\n|\r)$",
            "",
            updated_content
        )

    _atomic_write(target, updated_content)

    return (
        f"Deleted lines {start_line}-{end_line} "
        f"from {file_path}."
    )

def replace_file_lines(
    file_path: str,
    start_line: int,
    end_line: int,
    replace_text: str
) -> str:
    if not isinstance(replace_text, str):
        raise TypeError("replace_text must be a string.")

    if not replace_text:
        raise ValueError("replace_text must not be empty.")

    if "\x00" in replace_text:
        raise ValueError("replace_text must not contain NUL characters.")

    target = resolve_workspace_file(file_path)
    original_bytes = target.read_bytes()

    try:
        original_content = original_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Target file must contain valid UTF-8 text."
        ) from error

    original_newline = _detect_newline(original_content)

    try:
        delete_result = delete_file_lines(
            file_path,
            start_line,
            end_line
        )

        insert_result = insert_file_lines(
            file_path,
            start_line,
            replace_text,
            _newline_override=original_newline
        )

    except Exception as operation_error:
        try:
            _atomic_write(target, original_content)
        except Exception as rollback_error:
            raise RuntimeError(
                "Replace operation failed, and restoring the "
                "original file also failed. "
                f"Operation error: {operation_error}. "
                f"Rollback error: {rollback_error}."
            ) from rollback_error

        raise

    return (
        f"Replaced lines {start_line}-{end_line} "
        f"in {file_path}.\n"
        f"{delete_result}\n"
        f"{insert_result}"
    )


