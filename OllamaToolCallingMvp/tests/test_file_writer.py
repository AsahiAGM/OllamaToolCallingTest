import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.file_writer import insert_file_lines


class TestInsertFileLines(unittest.TestCase):

    def _insert(self, root: Path, initial: bytes, line: int, text: str) -> bytes:
        target = root / "sample.txt"
        target.write_bytes(initial)

        with patch(
            "tools.file_writer.resolve_workspace_file",
            return_value=target
        ):
            insert_file_lines("sample.txt", line, text)

        return target.read_bytes()

    def test_insert_at_file_start(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 1, "new"
            )
        self.assertEqual(result, b"new\nalpha\nbeta\n")

    def test_insert_in_middle(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\ngamma\n", 2, "new"
            )
        self.assertEqual(result, b"alpha\nnew\nbeta\ngamma\n")

    def test_insert_at_file_end(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 3, "new"
            )
        self.assertEqual(result, b"alpha\nbeta\nnew\n")

    def test_insert_multiple_lines(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 2, "one\ntwo"
            )
        self.assertEqual(result, b"alpha\none\ntwo\nbeta\n")

    def test_lf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb\n", 2, "x"
            )
        self.assertNotIn(b"\r\n", result)
        self.assertEqual(result, b"a\nx\nb\n")

    def test_crlf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\r\nb\r\n", 2, "x\ny"
            )
        self.assertEqual(result, b"a\r\nx\r\ny\r\nb\r\n")

    def test_existing_trailing_newline_is_preserved_when_inserting_before_lines(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb\n", 2, "x"
            )
        self.assertTrue(result.endswith(b"\n"))

    def test_no_trailing_newline_is_preserved_when_appending_text_without_newline(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb", 3, "x"
            )
        self.assertEqual(result, b"a\nb\nx")
        self.assertFalse(result.endswith(b"\n"))

    def test_insert_into_empty_file(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(Path(temp_dir), b"", 1, "hello")
        self.assertEqual(result, b"hello")

    def test_blank_lines_are_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\n\nb\n", 3, "x"
            )
        self.assertEqual(result, b"a\n\nx\nb\n")

    def test_missing_file(self):
        with TemporaryDirectory() as temp_dir:
            with patch(
                "tools.file_writer.resolve_workspace_file",
                side_effect=FileNotFoundError
            ):
                with self.assertRaises(FileNotFoundError):
                    insert_file_lines("missing.txt", 1, "x")

    def test_absolute_path_rejected_by_shared_resolver(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                side_effect=ValueError("Absolute paths are not allowed.")
            ):
                with self.assertRaises(ValueError):
                    insert_file_lines(str(target), 1, "x")

    def test_workspace_escape_rejected_by_shared_resolver(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=ValueError("File path is outside the workspace.")
        ):
            with self.assertRaises(ValueError):
                insert_file_lines("../outside.txt", 1, "x")

    def test_invalid_insert_line(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                for invalid in (0, -1, True, 1.5, "1"):
                    with self.subTest(insert_line=invalid):
                        with self.assertRaises(ValueError):
                            insert_file_lines("sample.txt", invalid, "x")

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 3, "x")

    def test_invalid_insert_text(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(TypeError):
                    insert_file_lines("sample.txt", 1, 123)

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 1, "")

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 1, "bad\x00text")


if __name__ == "__main__":
    unittest.main()
