
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.file_reader import read_file_lines


class TestReadFileLines(unittest.TestCase):

    def test_read_selected_lines(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "sample.py"
            target.write_text(
                "line 1\nline 2\nline 3\n",
                encoding="utf-8"
            )

            with patch(
                "tools.file_reader.get_workspace_root",
                return_value=root
            ):
                result = read_file_lines("sample.py", 2, 3)

        self.assertEqual(result, "2: line 2\n3: line 3")

    def test_file_not_found(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_reader.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(FileNotFoundError):
                    read_file_lines("missing.py", 1, 1)

    def test_absolute_path_rejected(self):
        with self.assertRaises(ValueError):
            read_file_lines("/outside/file.py", 1, 1)

    def test_invalid_line_range(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "sample.py").write_text(
                "line 1\nline 2\n",
                encoding="utf-8"
            )

            with patch(
                "tools.file_reader.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    read_file_lines("sample.py", 1, 3)

                with self.assertRaises(ValueError):
                    read_file_lines("sample.py", 3, 2)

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
                    read_file_lines("../outside.py", 1, 1)


if __name__ == "__main__":
    unittest.main()
