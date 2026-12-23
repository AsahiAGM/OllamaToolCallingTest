from typing import Any, List

from dataclasses import dataclass


def get_record_type(record_id: str) -> str:
    """Extract record type from record_id prefix."""
    return record_id.split("_")[0]


@dataclass
class RecordIndexEntry:
    record_id: str
    record_type: str
    session_id: str
    index: int
    record: dict[str, Any]


def extract_session_id(record: dict[str, Any]) -> str | None:
    """Extract session ID from record."""
    return record.get("session_id")


class ReferenceValidator:
    def __init__(self) -> None:
        self.record_indices: dict[str, list[RecordIndexEntry]] = {}
        self.issues: List["ValidationIssue"] = []

    def validate_records(self, records: List[dict[str, Any]]) -> List["ValidationIssue"]:
        """Validate reference relationships in the given records."""
        # Step 1: Build record index and detect duplicates
        self._build_record_index(records)

        # Step 2: Validate previous_record_id (for R02/R03 only, excluding corrections)
        self._validate_previous_record_ids()

        # Step 3: Validate correction_of_record_id for all records
        self._validate_correction_records()

        return self.issues

    def _build_record_index(self, records: List[dict[str, Any]]) -> None:
        """Build index of records by their IDs, detecting duplicates."""
        self.record_indices.clear()
        self.record_indices = {}

        for index, record in enumerate(records):
            record_id = record.get("record_id")
            record_type = get_record_type(record_id)
            session_id = extract_session_id(record)
            correction_of_record_id = record.get("correction_of_record_id", None)

            # Detect duplicate record IDs
            if record_id in self.record_indices:
                existing_entry = self.record_indices[record_id][0]
                from validation_report import ValidationSeverity, ValidationIssue

                issue = ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="DUPLICATE_RECORD_ID",
                    message=f"Duplicate record ID detected: {record_id}",
                    record_id=record_id,
                    field="record_id",
                    source_path=None,
                    line_number=None,
                )
                self.issues.append(issue)

            entry = RecordIndexEntry(
                record_id=record_id,
                record_type=record_type,
                session_id=session_id or "",
                index=index,
                record=record,
            )

            # Store in index (append to list to handle duplicates)
            if record_id not in self.record_indices:
                self.record_indices[record_id] = []
            self.record_indices[record_id].append(entry)

    def _validate_previous_record_ids(self) -> None:
        """Validate previous_record_id for R02 and R03 records."""
        # Collect normal (non-correction) R02/R03 records per session
        normal_records_by_session: dict[str, List[RecordIndexEntry]] = {}

        for record_id, entries in self.record_indices.items():
            entry = entries[0]  # Use first occurrence
            if entry.record_type in ("R02", "R03"):
                is_correction = entry.record.get("correction_of_record_id") is not None
                session_id = entry.session_id

                if is_correction:
                    continue  # Skip correction records for previous_record_id validation

                if session_id not in normal_records_by_session:
                    normal_records_by_session[session_id] = []
                normal_records_by_session[session_id].append(entry)

        # Sort by index within each session
        for session_id in normal_records_by_session:
            normal_records_by_session[session_id].sort(key=lambda e: e.index)

        # Validate previous_record_id for each record
        for record_id, entries in self.record_indices.items():
            entry = entries[0]

            if entry.record_type not in ("R02", "R03"):
                continue

            is_correction = entry.record.get("correction_of_record_id") is not None
            if is_correction:
                continue  # Skip correction records

            session_id = entry.session_id
            previous_record_id_field = entry.record.get("previous_record_id", None)
            expected_previous_record_id = None

            # Get the expected previous record (if any)
            if len(normal_records_by_session.get(session_id, [])) > 0:
                # Find all records in this session with index less than current
                earlier_records = [
                    e for e in normal_records_by_session[session_id]
                    if e.index < entry.index
                ]
                if earlier_records:
                    expected_previous_record_id = earlier_records[-1].record_id

            # Validate previous_record_id
            if previous_record_id_field is not None:
                if previous_record_id_field == "":
                    continue  # Null value in JSON becomes "" after conversion

                if previous_record_id_field is None or previous_record_id_field.strip() == "":
                    # First record in session should have null previous_record_id
                    if len(normal_records_by_session.get(session_id, [])) > 1:
                        from validation_report import ValidationSeverity, ValidationIssue

                        self.issues.append(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            code="REFERENCE_ORDER_INVALID",
                            message=f"First record in session should have null previous_record_id",
                            record_id=record_id,
                            field="previous_record_id",
                            source_path=None,
                            line_number=None,
                        ))
                    continue  # Valid

                if expected_previous_record_id is None:
                    # Should be first record but has non-null previous_record_id
                    from validation_report import ValidationSeverity, ValidationIssue

                    self.issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="REFERENCE_ORDER_INVALID",
                        message=f"Record should not have previous_record_id as it's the first in its chain",
                        record_id=record_id,
                        field="previous_record_id",
                        source_path=None,
                        line_number=None,
                    ))
                elif previous_record_id_field != expected_previous_record_id:
                    # Check if referenced record exists and is valid
                    if previous_record_id_field not in self.record_indices:
                        from validation_report import ValidationSeverity, ValidationIssue

                        self.issues.append(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            code="REFERENCE_NOT_FOUND",
                            message=f"Referenced record {previous_record_id_field} does not exist",
                            record_id=record_id,
                            field="previous_record_id",
                            source_path=None,
                            line_number=None,
                        ))
                    else:
                        referenced_entry = self.record_indices[previous_record_id_field][0]

                        # Check type mismatch (should be R02 or R03)
                        if referenced_entry.record_type not in ("R02", "R03"):
                            from validation_report import ValidationSeverity, ValidationIssue

                            self.issues.append(ValidationIssue(
                                severity=ValidationSeverity.ERROR,
                                code="REFERENCE_TYPE_MISMATCH",
                                message=f"Referenced record type {referenced_entry.record_type} is not R02/R03",
                                record_id=record_id,
                                field="previous_record_id",
                                source_path=None,
                                line_number=None,
                            ))
                        elif referenced_entry.session_id != session_id:
                            from validation_report import ValidationSeverity, ValidationIssue

                            self.issues.append(ValidationIssue(
                                severity=ValidationSeverity.ERROR,
                                code="REFERENCE_SESSION_MISMATCH",
                                message=f"Session ID mismatch: {referenced_entry.session_id} != {session_id}",
                                record_id=record_id,
                                field="previous_record_id",
                                source_path=None,
                                line_number=None,
                            ))
                        elif referenced_entry.index >= entry.index:
                            from validation_report import ValidationSeverity, ValidationIssue

                            self.issues.append(ValidationIssue(
                                severity=ValidationSeverity.ERROR,
                                code="REFERENCE_ORDER_INVALID",
                                message=f"Referenced record appears after current record in input",
                                record_id=record_id,
                                field="previous_record_id",
                                source_path=None,
                                line_number=None,
                            ))

    def _validate_correction_records(self) -> None:
        """Validate correction_of_record_id for all records."""
        # Build a map of correction references to check for cycles and branches
        correction_chain_map: dict[str, str] = {}  # record_id -> previous correction target
        corrections_from_record: dict[str, list[str]] = {}  # source_record_id -> list of targets

        # Collect all correction records
        correction_records: List[RecordIndexEntry] = []
        normal_records: List[RecordIndexEntry] = []

        for record_id, entries in self.record_indices.items():
            entry = entries[0]
            is_correction = entry.record.get("correction_of_record_id") is not None
            correction_target = entry.record.get("correction_of_record_id", "")
            
            if is_correction:
                correction_records.append(entry)
            else:
                normal_records.append(entry)

        # Check for self-reference in correction records
        for record_id, entries in self.record_indices.items():
            entry = entries[0]
            correction_target = entry.record.get("correction_of_record_id", "")
            
            if not correction_target or correction_target.strip() == "":
                continue  # Normal records have null correction_of_record_id

            if correction_target == record_id:
                from validation_report import ValidationSeverity, ValidationIssue

                self.issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="CORRECTION_SELF_REFERENCE",
                    message=f"Record cannot reference itself in correction_of_record_id",
                    record_id=record_id,
                    field="correction_of_record_id",
                    source_path=None,
                    line_number=None,
                ))

        # Check for cycles in correction references
        def detect_cycle(start_id: str, current_id: str, path: List[str]) -> bool:
            if current_id == start_id:
                return True  # Found cycle
            if current_id not in self.record_indices:
                return False  # Referenced record doesn't exist
            
            target_entry = self.record_indices[current_id][0]
            target_correction = target_entry.record.get("correction_of_record_id", "")
            
            if not target_correction or target_correction.strip() == "":
                return False  # Normal record, no further chain

            # Continue traversal
            return detect_cycle(start_id, target_correction, path + [current_id])

        for record_id, entries in self.record_indices.items():
            entry = entries[0]
            correction_target = entry.record.get("correction_of_record_id", "")
            
            if not correction_target or correction_target.strip() == "":
                continue  # Normal records don't participate in cycles

            # Check for cycle starting from this record
            target_entry = self.record_indices[correction_target][0] if correction_target in self.record_indices else None
            if target_entry is not None:
                target_type = target_entry.record_type
                session_match = (target_entry.session_id == entry.session_id)

                if target_type != entry.record_type and session_match:
                    from validation_report import ValidationSeverity, ValidationIssue

                    self.issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="REFERENCE_TYPE_MISMATCH",
                        message=f"Correction target type {target_type} differs from source {entry.record_type}",
                        record_id=record_id,
                        field="correction_of_record_id",
                        source_path=None,
                        line_number=None,
                    ))
                elif target_entry.session_id != entry.session_id:
                    from validation_report import ValidationSeverity, ValidationIssue

                    self.issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="REFERENCE_SESSION_MISMATCH",
                        message=f"Correction session ID mismatch",
                        record_id=record_id,
                        field="correction_of_record_id",
                        source_path=None,
                        line_number=None,
                    ))

                # Detect cycle
                if detect_cycle(record_id, correction_target, [record_id]):
                    from validation_report import ValidationSeverity, ValidationIssue

                    self.issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="CORRECTION_CYCLE",
                        message=f"Circular correction reference detected",
                        record_id=record_id,
                        field="correction_of_record_id",
                        source_path=None,
                        line_number=None,
                    ))

        # Check for multiple corrections from same source (branching)
        corrections_from_record = self._build_corrections_from_map()

        for source_id, targets in corrections_from_record.items():
            if len(targets) > 1:
                from validation_report import ValidationSeverity, ValidationIssue

                self.issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="MULTIPLE_CORRECTIONS",
                    message=f"Multiple records reference the same correction target {targets[0]}",
                    record_id=source_id,
                    field="correction_of_record_id",
                    source_path=None,
                    line_number=None,
                ))

    def _build_corrections_from_map(self) -> dict[str, list[str]]:
        """Build map of correction targets to their sources."""
        corrections_from_record: dict[str, list[str]] = {}

        for record_id, entries in self.record_indices.items():
            entry = entries[0]
            correction_target = entry.record.get("correction_of_record_id", "")

            if not correction_target or correction_target.strip() == "":
                continue  # Normal records don't participate in corrections

            # Use first occurrence
            target_entry = self.record_indices[correction_target][0] if correction_target in self.record_indices else None
            
            if target_entry is not None:
                target_type = target_entry.record_type
                session_match = (target_entry.session_id == entry.session_id)

                if target_type == entry.record_type and session_match:
                    if correction_target not in corrections_from_record:
                        corrections_from_record[correction_target] = []
                    corrections_from_record[correction_target].append(record_id)

        return corrections_from_record