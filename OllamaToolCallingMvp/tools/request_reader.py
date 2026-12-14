
import json
from pathlib import Path

def read_request() -> str:
    project_root = Path(__file__).resolve().parent.parent
    request_path = project_root / "data" / "request.json"

    with request_path.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    return request_data["content"]

def get_request_title() -> str:
    project_root = Path(__file__).resolve().parent.parent
    request_path = project_root / "data" / "request.json"

    with request_path.open("r", encoding="utf-8") as file:
        request_data = json.load(file)

    return request_data["title"]