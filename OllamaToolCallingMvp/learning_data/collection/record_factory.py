from typing import Any
from .id_generator import IdGenerator

class RecordFactory:
    def __init__(
        self,
        id_generator: IdGenerator,
        *,
        oca_version: str,
        collector_version: str,
        environment: dict[str, Any],
    ):
        """Initialize RecordFactory.

        Args:
            id_generator: An instance of IdGenerator for generating record IDs.
            oca_version: The OCA version string.
            collector_version: The data collector version string.
            environment: Dictionary of environment information.

        TODO: 将来的な設計改善方針

        - DIによって環境情報を外部から注入する構造は維持する。
        - 注入された環境情報について、呼び出し側が後から変更しても RecordFactory 側の環境情報が変化しない設計にする。
        - 生成済み Record の環境情報も、呼び出し側から意図せず変更されない設計を検討する。
        - 実現方法の詳細は将来の設計・実装タスクで決定する。

        現時点では、辞書のコピー、読み取り専用化、その他のイミュータブル化処理を追加していません。
        """
        self.id_generator = id_generator
        self.oca_version = oca_version
        self.collector_version = collector_version
        self.environment = environment
        
    def create_record(
        self,
        record_type: str,
        session_id: str,
        record_data: dict[str, Any],
        correction_of_record_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a Raw Data Record.

        Args:
            record_type: One of "R00", "R01", "R02", "R03", "R04"
            session_id: Session ID for the record (UUIDv7 string)
            record_data: Dictionary containing record-specific fields
            correction_of_record_id: Optional correction record ID

        Returns:
            dict[str, Any]: A complete record dictionary with common and specific fields

        Raises:
            TypeError: If session_id is not a str or record_data is not a dict
            ValueError: If record_data contains common field keys
        """
        # Validate session_id type
        if not isinstance(session_id, str):
            raise TypeError(f"session_id must be a str, got {type(session_id).__name__}")

        # Validate record_data type
        if not isinstance(record_data, dict):
            raise TypeError(f"record_data must be a dict, got {type(record_data).__name__}")

        # Check for common field keys in record_data (prevent accidental overwrite)
        COMMON_FIELD_KEYS = {
            "record_id",
            "session_id",
            "correction_of_record_id",
            "logical_schema_version",
            "physical_schema_version",
            "oca_version",
            "collector_version",
            "environment",
        }
        if not COMMON_FIELD_KEYS.isdisjoint(record_data.keys()):
            overlapping_keys = sorted(COMMON_FIELD_KEYS.intersection(record_data.keys()))
            raise ValueError(
                f"record_data contains common field keys that should not be overwritten: {', '.join(f'\"{k}\"' for k in overlapping_keys)}"
            )

        # Generate record ID using IdGenerator (handles type/value validation)
        record_id = self.id_generator.generate_record_id(record_type)

        # Build the complete record
        return {
            # Common fields
            "record_id": record_id,
            "session_id": session_id,
            "correction_of_record_id": correction_of_record_id,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": self.oca_version,
            "collector_version": self.collector_version,
            "environment": self.environment,
            # Record-specific fields (passed from record_data)
            **record_data,
        }
