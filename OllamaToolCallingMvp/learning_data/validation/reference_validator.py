from typing import Any

from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationSeverity,
)


def get_record_type(record_id: str) -> str:
    """Extract the record type from a record ID."""
    return record_id.split("_", 1)[0]


class ReferenceValidator:
    """Validate references between records."""

    def validate_records(
        self,
        records: list[dict[str, Any]],
    ) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        issue_keys: set[tuple[str, str | None, str | None]] = set()

        def add_issue(
            code: str,
            message: str,
            record_id: str,
            field: str,
        ) -> None:
            key = (code, record_id, field)

            if key in issue_keys:
                return

            issue_keys.add(key)
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code=code,
                    message=message,
                    record_id=record_id,
                    field=field,
                    source_path=None,
                    line_number=None,
                )
            )

        # Build an index preserving all occurrences of each ID.
        record_indices: dict[str, list[dict[str, Any]]] = {}

        for index, record in enumerate(records):
            record_id = record["record_id"]
            entry = {
                "record": record,
                "record_id": record_id,
                "record_type": get_record_type(record_id),
                "session_id": record["session_id"],
                "index": index,
            }
            record_indices.setdefault(record_id, []).append(entry)

        # Report each duplicated ID exactly once.
        for record_id, entries in record_indices.items():
            if len(entries) > 1:
                add_issue(
                    "DUPLICATE_RECORD_ID",
                    f"Duplicate record ID detected: {record_id}",
                    record_id,
                    "record_id",
                )

        # Only unique IDs can be used for reference validation.
        unique_records = {
            record_id: entries[0]
            for record_id, entries in record_indices.items()
            if len(entries) == 1
        }

        # Validate previous_record_id for normal R02/R03 records.
        normal_chain_by_session: dict[str, list[dict[str, Any]]] = {}

        for record_id, entry in unique_records.items():
            record = entry["record"]

            if entry["record_type"] not in ("R02", "R03"):
                continue

            if record.get("correction_of_record_id") is not None:
                continue

            normal_chain_by_session.setdefault(
                entry["session_id"], []
            ).append(entry)

        for session_entries in normal_chain_by_session.values():
            session_entries.sort(key=lambda item: item["index"])

            for position, entry in enumerate(session_entries):
                record = entry["record"]
                record_id = entry["record_id"]
                actual_previous_id = record.get("previous_record_id")

                expected_previous_id = (
                    session_entries[position - 1]["record_id"]
                    if position > 0
                    else None
                )

                if actual_previous_id is None:
                    if expected_previous_id is not None:
                        add_issue(
                            "REFERENCE_ORDER_INVALID",
                            "A non-first normal record must reference "
                            "the immediately preceding normal record.",
                            record_id,
                            "previous_record_id",
                        )
                    continue

                if actual_previous_id not in record_indices:
                    add_issue(
                        "REFERENCE_NOT_FOUND",
                        f"Referenced record does not exist: "
                        f"{actual_previous_id}",
                        record_id,
                        "previous_record_id",
                    )
                    continue

                if actual_previous_id not in unique_records:
                    continue

                target = unique_records[actual_previous_id]

                if target["record_type"] not in ("R02", "R03"):
                    add_issue(
                        "REFERENCE_TYPE_MISMATCH",
                        "previous_record_id must reference an R02 or R03 record.",
                        record_id,
                        "previous_record_id",
                    )

                if target["session_id"] != entry["session_id"]:
                    add_issue(
                        "REFERENCE_SESSION_MISMATCH",
                        "Referenced record belongs to another session.",
                        record_id,
                        "previous_record_id",
                    )

                if target["index"] >= entry["index"]:
                    add_issue(
                        "REFERENCE_ORDER_INVALID",
                        "Referenced record must precede the current record.",
                        record_id,
                        "previous_record_id",
                    )

                if actual_previous_id != expected_previous_id:
                    add_issue(
                        "REFERENCE_ORDER_INVALID",
                        "Record must reference the immediately preceding "
                        "normal R02/R03 record in its session.",
                        record_id,
                        "previous_record_id",
                    )

        # Collect valid correction edges.
        correction_edges: dict[str, str] = {}
        correction_children: dict[str, list[str]] = {}

        for record_id, entry in unique_records.items():
            record = entry["record"]
            target_id = record.get("correction_of_record_id")

            if target_id is None:
                continue

            if target_id == record_id:
                add_issue(
                    "CORRECTION_SELF_REFERENCE",
                    "A record cannot reference itself as its correction source.",
                    record_id,
                    "correction_of_record_id",
                )
                continue

            if target_id not in record_indices:
                add_issue(
                    "REFERENCE_NOT_FOUND",
                    f"Correction target does not exist: {target_id}",
                    record_id,
                    "correction_of_record_id",
                )
                continue

            if target_id not in unique_records:
                continue

            target = unique_records[target_id]

            type_matches = (
                target["record_type"] == entry["record_type"]
            )
            session_matches = (
                target["session_id"] == entry["session_id"]
            )

            if not type_matches:
                add_issue(
                    "REFERENCE_TYPE_MISMATCH",
                    "Correction target must have the same record type.",
                    record_id,
                    "correction_of_record_id",
                )

            if not session_matches:
                add_issue(
                    "REFERENCE_SESSION_MISMATCH",
                    "Correction target must belong to the same session.",
                    record_id,
                    "correction_of_record_id",
                )

            # Keep edges for cycle detection even if type/session is invalid.
            correction_edges[record_id] = target_id

            # Add ALL correction edges to correction_children for branch detection,
            # regardless of type/session matches. Branch detection is independent
            # of type/session validation (per specification 5.1).
            correction_children.setdefault(target_id, []).append(record_id)

            # Type and session mismatches are reported separately via Issues.
        # Detect cycles iteratively. Each record has at most one outgoing edge.
        visited: set[str] = set()

        for start_id in unique_records:
            if start_id in visited:
                continue

            path: list[str] = []
            path_positions: dict[str, int] = {}
            current_id: str | None = start_id

            while (
                current_id is not None
                and current_id in correction_edges
                and current_id not in visited
                and current_id not in path_positions
            ):
                path_positions[current_id] = len(path)
                path.append(current_id)
                current_id = correction_edges[current_id]

            if current_id is not None and current_id in path_positions:
                cycle_start = path_positions[current_id]

                for cycle_record_id in path[cycle_start:]:
                    add_issue(
                        "CORRECTION_CYCLE",
                        "Circular correction reference detected.",
                        cycle_record_id,
                        "correction_of_record_id",
                    )

            visited.update(path)

        # Detect branching: each source may have at most one direct correction.
        for target_id, child_ids in correction_children.items():
            if len(child_ids) <= 1:
                continue

            for correction_record_id in child_ids:
                add_issue(
                    "MULTIPLE_CORRECTIONS",
                    f"Multiple corrections reference the same source: "
                    f"{target_id}",
                    correction_record_id,
                    "correction_of_record_id",
                )

        return issues
