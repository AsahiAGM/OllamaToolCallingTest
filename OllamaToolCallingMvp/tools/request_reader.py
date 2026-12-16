
import json
from pathlib import Path


def read_request() -> str:
    project_root = Path(__file__).resolve().parent.parent
    data_dir = project_root / "data"
    request_path = data_dir / "request.json"

    with request_path.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    if "content_file" in request_data:
        content_file = request_data["content_file"]

        if not isinstance(content_file, str) or not content_file.strip():
            raise ValueError("content_file must be a non-empty string.")

        content_path = (data_dir / content_file).resolve()
        resolved_data_dir = data_dir.resolve()

        if not content_path.is_relative_to(resolved_data_dir):
            raise ValueError("content_file must be inside the data directory.")

        return content_path.read_text(encoding="utf-8")

    return request_data["content"]


def get_request_title() -> str:
    project_root = Path(__file__).resolve().parent.parent
    request_path = project_root / "data" / "request.json"

    with request_path.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    return request_data["title"]