
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.file_reader import read_file_lines


class TestReadFileLines(unittest.TestCase):

    def _read(self, target: Path, *args) -> str:
        with patch(
            "tools.file_reader.resolve_workspace_file",
            return_value=target
        ):
            return read_file_lines("sample.py", *args)

    def test_read_selected_lines(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text(
                "line 1\nline 2\nline 3\n",
                encoding="utf-8"
            )

            result = self._read(target, 2, 3)

        self.assertEqual(
            result,
            "Total lines: 3\n2: line 2\n3: line 3"
        )

    def test_omitted_end_line_reads_to_eof(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text(
                "line 1\nline 2\nline 3\n",
                encoding="utf-8"
            )

            result = self._read(target, 2)

        self.assertEqual(
            result,
            "Total lines: 3\n2: line 2\n3: line 3"
        )

    def test_start_line_one_reads_entire_file(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\nline 2", encoding="utf-8")

            result = self._read(target, 1)

        self.assertEqual(
            result,
            "Total lines: 2\n1: line 1\n2: line 2"
        )

    def test_empty_file_can_be_read_from_line_one(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_bytes(b"")

            result = self._read(target, 1)

        self.assertEqual(result, "Total lines: 0\n")

    def test_start_line_beyond_eof_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\nline 2\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "start_line"):
                self._read(target, 3)

    def test_start_line_two_is_rejected_for_empty_file(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_bytes(b"")

            with self.assertRaisesRegex(ValueError, "start_line"):
                self._read(target, 2)

    def test_total_lines_include_blank_lines(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\n\nline 3\n", encoding="utf-8")

            result = self._read(target, 1)

        self.assertEqual(
            result,
            "Total lines: 3\n1: line 1\n2: \n3: line 3"
        )

    def test_trailing_newline_does_not_add_an_extra_line(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\nline 2\n", encoding="utf-8")

            result = self._read(target, 1)

        self.assertTrue(result.startswith("Total lines: 2\n"))

    def test_end_line_beyond_eof_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\nline 2\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "end_line"):
                self._read(target, 1, 3)

    def test_end_line_before_start_line_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\nline 2\n", encoding="utf-8")

            with self.assertRaises(ValueError):
                self._read(target, 2, 1)

    def test_invalid_start_line_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.py"
            target.write_text("line 1\n", encoding="utf-8")

            for invalid in (0, -1, True, 1.5, "1"):
                with self.subTest(start_line=invalid):
                    with self.assertRaises(ValueError):
                        self._read(target, invalid)

    def test_file_not_found(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_reader.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(FileNotFoundError):
                    read_file_lines("missing.py", 1)

    def test_absolute_path_rejected(self):
        with self.assertRaises(ValueError):
            read_file_lines("/outside/file.py", 1)

    def test_workspace_escape_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            outside = root.parent / "outside.py"
            outside.write_text("outside", encoding="utf-8")

            with patch(
                "tools.file_reader.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    read_file_lines("../outside.py", 1)


if __name__ == "__main__":
    unittest.main()
