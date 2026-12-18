
import json
from pathlib import Path
from threading import Lock
from typing import Any


class DataCollector:
    """
    Collects RawData records and persists them in JSONL format.

    One record is written as one JSON object on one line.
    """

    def __init__(self, output_path: str | Path):
        self.output_path = Path(output_path)
        self._lock = Lock()

    def append_record(self, record: dict[str, Any]) -> None:
        """
        Append one RawData record to the JSONL file.

        Schema validation and record construction will be
        implemented after the physical schema is defined.
        """

        if not isinstance(record, dict):
            raise TypeError("record must be a dictionary.")

        serialized = json.dumps(
            record,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        )

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        line = serialized + "\n"

        with self._lock:
            with self.output_path.open(
                "a",
                encoding="utf-8",
                newline=""
            ) as file:
                file.write(line)
                file.flush()
