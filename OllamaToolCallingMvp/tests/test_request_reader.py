
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.request_reader import read_request


class TestReadRequest(unittest.TestCase):

    def test_read_request_success(self):
        test_data = {
            "id": 1,
            "title": "test",
            "type": "tool prompt",
            "content": "hello, world!!"
        }

        with TemporaryDirectory() as temp_dir:
            request_path = Path(temp_dir) / "data" / "request.json"
            request_path.parent.mkdir()

            with request_path.open("w", encoding="utf-8") as file:
                json.dump(test_data, file)

            with patch(
                "tools.request_reader.Path.resolve",
                return_value=Path(temp_dir) / "tools" / "request_reader.py"
            ):
                result = read_request()

        self.assertEqual(result, "hello, world!!")

    def test_request_file_not_found(self):
        with patch(
            "tools.request_reader.Path.resolve",
            return_value=Path("C:/nonexistent/tools/request_reader.py")
        ):
            with self.assertRaises(FileNotFoundError):
                read_request()

    def test_invalid_json(self):
        with TemporaryDirectory() as temp_dir:
            request_path = Path(temp_dir) / "data" / "request.json"
            request_path.parent.mkdir()

            request_path.write_text("{invalid json}", encoding="utf-8")

            with patch(
                "tools.request_reader.Path.resolve",
                return_value=Path(temp_dir) / "tools" / "request_reader.py"
            ):
                with self.assertRaises(json.JSONDecodeError):
                    read_request()

    def test_missing_content_field(self):
        test_data = {
            "id": 1,
            "title": "test",
            "type": "tool prompt"
        }

        with TemporaryDirectory() as temp_dir:
            request_path = Path(temp_dir) / "data" / "request.json"
            request_path.parent.mkdir()

            request_path.write_text(
                json.dumps(test_data),
                encoding="utf-8"
            )

            with patch(
                "tools.request_reader.Path.resolve",
                return_value=Path(temp_dir) / "tools" / "request_reader.py"
            ):
                with self.assertRaises(KeyError):
                    read_request()


if __name__ == "__main__":
    unittest.main()
