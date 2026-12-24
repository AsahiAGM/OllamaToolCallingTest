
import json
from pathlib import Path


# Path Configuration
PROJECT_ROOT = Path(
    r"C:\Users\Asahi\Development\OllamaToolCallingTest\OllamaToolCallingMvp"
)

DATA_DIR = PROJECT_ROOT / "data"
REQUEST_PATH = DATA_DIR / "request.json"


def read_request() -> str:
    with REQUEST_PATH.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    if "content_file" in request_data:
        content_file = request_data["content_file"]

        if not isinstance(content_file, str) or not content_file.strip():
            raise ValueError("content_file must be a non-empty string.")

        content_path = (DATA_DIR / content_file).resolve()
        resolved_data_dir = DATA_DIR.resolve()

        if not content_path.is_relative_to(resolved_data_dir):
            raise ValueError("content_file must be inside the data directory.")

        return content_path.read_text(encoding="utf-8")

    return request_data["content"]


def get_request_title() -> str:
    with REQUEST_PATH.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    return request_data["title"]
