from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ValidationSeverity(str, Enum):
    CRITICAL = "Critical"
    ERROR = "Error"
    WARNING = "Warning"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    severity: ValidationSeverity
    code: str
    message: str
    record_id: str | None = None
    field: str | None = None
    source_path: str | None = None
    line_number: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.severity, ValidationSeverity):
            raise TypeError("severity must be a ValidationSeverity.")

        if not isinstance(self.code, str) or not self.code.strip():
            raise ValueError("code must be a non-empty string.")

        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("message must be a non-empty string.")

        if self.line_number is not None:
            if type(self.line_number) is not int or self.line_number < 1:
                raise ValueError("line_number must be a positive integer.")


@dataclass(slots=True)
class ValidationReport:
    session_id: str
    validator_version: str
    schema_version: str
    validated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    issues: list[ValidationIssue] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, str) or not self.session_id.strip():
            raise ValueError("session_id must be a non-empty string.")

        if (
            not isinstance(self.validator_version, str)
            or not self.validator_version.strip()
        ):
            raise ValueError("validator_version must be a non-empty string.")

        if (
            not isinstance(self.schema_version, str)
            or not self.schema_version.strip()
        ):
            raise ValueError("schema_version must be a non-empty string.")

        if not isinstance(self.validated_at, datetime):
            raise TypeError("validated_at must be a datetime.")

        if (
            self.validated_at.tzinfo is None
            or self.validated_at.utcoffset() is None
        ):
            raise ValueError("validated_at must be timezone-aware.")

        if not isinstance(self.issues, list):
            raise TypeError("issues must be a list.")

        if not all(isinstance(issue, ValidationIssue) for issue in self.issues):
            raise TypeError("issues must contain only ValidationIssue objects.")

    @property
    def is_valid(self) -> bool:
        return not any(
            issue.severity in (
                ValidationSeverity.CRITICAL,
                ValidationSeverity.ERROR,
            )
            for issue in self.issues
        )

    def add_issue(self, issue: ValidationIssue) -> None:
        if not isinstance(issue, ValidationIssue):
            raise TypeError("issue must be a ValidationIssue.")

        self.issues.append(issue)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "validated_at": self.validated_at.isoformat(),
            "validator_version": self.validator_version,
            "schema_version": self.schema_version,
            "is_valid": self.is_valid,
            "issues": [
                {
                    "severity": issue.severity.value,
                    "code": issue.code,
                    "message": issue.message,
                    "record_id": issue.record_id,
                    "field": issue.field,
                    "source_path": issue.source_path,
                    "line_number": issue.line_number,
                }
                for issue in self.issues
            ],
        }
