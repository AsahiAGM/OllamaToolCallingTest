from datetime import datetime
from typing import Any

from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationSeverity,
)


class LifecycleValidator:
    """Validate minimum lifecycle consistency for normal Session records."""

    LIFECYCLE_R00_COUNT_INVALID = "LIFECYCLE_R00_COUNT_INVALID"
    LIFECYCLE_R01_COUNT_INVALID = "LIFECYCLE_R01_COUNT_INVALID"
    LIFECYCLE_R04_COUNT_EXCEEDED = "LIFECYCLE_R04_COUNT_EXCEEDED"
    LIFECYCLE_COMPLETED_AT_MISSING = "LIFECYCLE_COMPLETED_AT_MISSING"
    LIFECYCLE_TIMESTAMP_ORDER_INVALID = "LIFECYCLE_TIMESTAMP_ORDER_INVALID"
    LIFECYCLE_INTERACTION_WITHOUT_START = (
        "LIFECYCLE_INTERACTION_WITHOUT_START"
    )

    def validate_records(
        self,
        records: list[dict[str, Any]],
    ) -> list[ValidationIssue]:
        """Validate lifecycle counts and timestamp relationships."""
        issues: list[ValidationIssue] = []

        sessions: dict[str, list[dict[str, Any]]] = {}
        for record in records:
            session_id = record["session_id"]
            sessions.setdefault(session_id, []).append(record)

        for session_records in sessions.values():
            normal_records = [
                record
                for record in session_records
                if record.get("correction_of_record_id") is None
            ]

            records_by_type: dict[str, list[dict[str, Any]]] = {
                record_type: []
                for record_type in ("R00", "R01", "R02", "R03", "R04")
            }

            for record in normal_records:
                record_id = record["record_id"]
                record_type = record_id.split("_", 1)[0]

                if record_type in records_by_type:
                    records_by_type[record_type].append(record)

            r00_records = records_by_type["R00"]
            r01_records = records_by_type["R01"]
            r02_records = records_by_type["R02"]
            r03_records = records_by_type["R03"]
            r04_records = records_by_type["R04"]

            if len(r00_records) != 1:
                issues.append(
                    self._create_count_issue(
                        self.LIFECYCLE_R00_COUNT_INVALID,
                        "通常 R00 は Session 内に 1 件必要です。",
                    )
                )

            if len(r01_records) != 1:
                issues.append(
                    self._create_count_issue(
                        self.LIFECYCLE_R01_COUNT_INVALID,
                        "通常 R01 は Session 内に 1 件必要です。",
                    )
                )

            if len(r04_records) > 1:
                for record in r04_records:
                    issues.append(
                        self._create_count_issue(
                            self.LIFECYCLE_R04_COUNT_EXCEEDED,
                            "通常 R04 は Session 内に最大 1 件です。",
                            record_id=record["record_id"],
                        )
                    )

            # Timestamp checks require exactly one normal R01.
            if len(r01_records) != 1:
                continue

            r01_record = r01_records[0]
            started_at = r01_record.get("started_at")
            completed_at = r01_record.get("completed_at")

            if completed_at is None:
                issues.append(
                    self._create_completed_at_missing_issue(r01_record)
                )

            started_dt = self._parse_timestamp(started_at)
            completed_dt = self._parse_timestamp(completed_at)

            # R01.started_at must not be later than R01.completed_at.
            if (
                started_dt is not None
                and completed_dt is not None
                and started_dt > completed_dt
            ):
                issues.append(
                    self._create_timestamp_order_issue(
                        r01_record,
                        "completed_at",
                    )
                )

            # R00.created_at must not be later than R01.started_at.
            if len(r00_records) == 1 and started_dt is not None:
                r00_created_dt = self._parse_timestamp(
                    r00_records[0].get("created_at")
                )

                if (
                    r00_created_dt is not None
                    and r00_created_dt > started_dt
                ):
                    issues.append(
                        self._create_timestamp_order_issue(
                            r00_records[0],
                            "created_at",
                        )
                    )

            # A Session without started_at cannot contain normal R02/R03.
            if started_at is None:
                if r02_records or r03_records:
                    interaction_record = (
                        r02_records[0] if r02_records else r03_records[0]
                    )
                    issues.append(
                        self._create_interaction_without_start_issue(
                            interaction_record
                        )
                    )

            # Normal R02/R03 timestamps must be inside the Session interval.
            if started_dt is not None and completed_dt is not None:
                for record in r02_records + r03_records:
                    created_dt = self._parse_timestamp(
                        record.get("created_at")
                    )

                    if created_dt is None:
                        continue

                    if not started_dt <= created_dt <= completed_dt:
                        issues.append(
                            self._create_timestamp_order_issue(
                                record,
                                "created_at",
                            )
                        )

            # R04.evaluated_at must not be earlier than R01.completed_at.
            if completed_dt is not None:
                for record in r04_records:
                    evaluated_dt = self._parse_timestamp(
                        record.get("evaluated_at")
                    )

                    if (
                        evaluated_dt is not None
                        and evaluated_dt < completed_dt
                    ):
                        issues.append(
                            self._create_timestamp_order_issue(
                                record,
                                "evaluated_at",
                            )
                        )

        return issues

    @staticmethod
    def _parse_timestamp(value: Any) -> datetime | None:
        """Parse an RFC3339-like timestamp and require timezone awareness."""
        if not isinstance(value, str):
            return None

        try:
            normalized = (
                value[:-1] + "+00:00"
                if value.endswith("Z")
                else value
            )
            parsed = datetime.fromisoformat(normalized)

            if parsed.tzinfo is None or parsed.utcoffset() is None:
                return None

            return parsed
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _create_count_issue(
        code: str,
        message: str,
        record_id: str | None = None,
    ) -> ValidationIssue:
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=code,
            message=message,
            record_id=record_id,
            field="record_id",
            source_path=None,
            line_number=None,
        )

    @staticmethod
    def _create_completed_at_missing_issue(
        record: dict[str, Any],
    ) -> ValidationIssue:
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=LifecycleValidator.LIFECYCLE_COMPLETED_AT_MISSING,
            message="R01.completed_at が None です。",
            record_id=record.get("record_id"),
            field="completed_at",
            source_path=None,
            line_number=None,
        )

    @staticmethod
    def _create_timestamp_order_issue(
        record: dict[str, Any],
        field: str,
    ) -> ValidationIssue:
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=LifecycleValidator.LIFECYCLE_TIMESTAMP_ORDER_INVALID,
            message=f"{field} の日時が Session の許容範囲外です。",
            record_id=record.get("record_id"),
            field=field,
            source_path=None,
            line_number=None,
        )

    @staticmethod
    def _create_interaction_without_start_issue(
        record: dict[str, Any],
    ) -> ValidationIssue:
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=LifecycleValidator.LIFECYCLE_INTERACTION_WITHOUT_START,
            message=(
                "Session.started_at が None であるにもかかわらず、"
                "通常 R02/R03 が存在します。"
            ),
            record_id=record.get("record_id"),
            field="started_at",
            source_path=None,
            line_number=None,
        )