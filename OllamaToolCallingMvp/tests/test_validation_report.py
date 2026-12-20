import unittest
from datetime import datetime, timezone

from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)


class TestValidationIssue(unittest.TestCase):

    def test_create_valid_issue(self):
        issue = ValidationIssue(
            severity=ValidationSeverity.WARNING,
            code="TIMESTAMP_REVERSED",
            message="Timestamp is earlier than the previous record.",
            record_id="R02_00000000-0000-7000-8000-000000000001",
            field="created_at",
            source_path="data/raw/session.jsonl",
            line_number=3,
        )

        self.assertEqual(issue.severity, ValidationSeverity.WARNING)
        self.assertEqual(issue.code, "TIMESTAMP_REVERSED")
        self.assertEqual(issue.line_number, 3)

    def test_reject_invalid_severity(self):
        with self.assertRaises(TypeError):
            ValidationIssue(
                severity="Warning",
                code="TEST",
                message="Test message",
            )

    def test_reject_empty_code(self):
        with self.assertRaises(ValueError):
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="",
                message="Test message",
            )

    def test_reject_empty_message(self):
        with self.assertRaises(ValueError):
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="TEST",
                message=" ",
            )

    def test_reject_invalid_line_number(self):
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="TEST",
                        message="Test message",
                        line_number=value,
                    )

    def test_issue_is_immutable(self):
        issue = ValidationIssue(
            severity=ValidationSeverity.WARNING,
            code="TEST",
            message="Test message",
        )

        with self.assertRaises(AttributeError):
            issue.code = "CHANGED"


class TestValidationReport(unittest.TestCase):

    def setUp(self):
        self.validated_at = datetime(
            2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc
        )

    def create_report(self):
        return ValidationReport(
            session_id="00000000-0000-7000-8000-000000000001",
            validator_version="1.0.0",
            schema_version="1.0.0",
            validated_at=self.validated_at,
        )

    def test_create_report(self):
        report = self.create_report()

        self.assertEqual(
            report.session_id,
            "00000000-0000-7000-8000-000000000001",
        )
        self.assertEqual(report.validated_at, self.validated_at)
        self.assertEqual(report.issues, [])
        self.assertTrue(report.is_valid)

    def test_default_validated_at_is_timezone_aware(self):
        report = ValidationReport(
            session_id="00000000-0000-7000-8000-000000000001",
            validator_version="1.0.0",
            schema_version="1.0.0",
        )

        self.assertIsNotNone(report.validated_at.tzinfo)
        self.assertIsNotNone(report.validated_at.utcoffset())

    def test_reject_naive_datetime(self):
        with self.assertRaises(ValueError):
            ValidationReport(
                session_id="session-1",
                validator_version="1.0.0",
                schema_version="1.0.0",
                validated_at=datetime(2026, 12, 20, 12, 0, 0),
            )

    def test_reject_empty_required_strings(self):
        for field_name in (
            "session_id",
            "validator_version",
            "schema_version",
        ):
            kwargs = {
                "session_id": "session-1",
                "validator_version": "1.0.0",
                "schema_version": "1.0.0",
                "validated_at": self.validated_at,
            }
            kwargs[field_name] = ""

            with self.subTest(field=field_name):
                with self.assertRaises(ValueError):
                    ValidationReport(**kwargs)

    def test_warning_does_not_invalidate_report(self):
        report = self.create_report()

        report.add_issue(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="TIMESTAMP_REVERSED",
                message="Timestamp reversal detected.",
            )
        )

        self.assertTrue(report.is_valid)

    def test_error_invalidates_report(self):
        report = self.create_report()

        report.add_issue(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="REFERENCE_NOT_FOUND",
                message="Referenced record does not exist.",
            )
        )

        self.assertFalse(report.is_valid)

    def test_critical_invalidates_report(self):
        report = self.create_report()

        report.add_issue(
            ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                code="INVALID_JSON",
                message="JSON parsing failed.",
            )
        )

        self.assertFalse(report.is_valid)

    def test_add_issue_rejects_other_types(self):
        report = self.create_report()

        with self.assertRaises(TypeError):
            report.add_issue("not an issue")

    def test_to_dict(self):
        report = self.create_report()

        report.add_issue(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="TIMESTAMP_REVERSED",
                message="Timestamp reversal detected.",
                record_id="R02_00000000-0000-7000-8000-000000000001",
                field="created_at",
                source_path="data/raw/session.jsonl",
                line_number=3,
            )
        )

        result = report.to_dict()

        self.assertEqual(result["session_id"], report.session_id)
        self.assertEqual(
            result["validated_at"],
            self.validated_at.isoformat(),
        )
        self.assertEqual(result["validator_version"], "1.0.0")
        self.assertEqual(result["schema_version"], "1.0.0")
        self.assertTrue(result["is_valid"])
        self.assertEqual(len(result["issues"]), 1)

        issue = result["issues"][0]

        self.assertEqual(issue["severity"], "Warning")
        self.assertEqual(issue["code"], "TIMESTAMP_REVERSED")
        self.assertEqual(issue["record_id"], "R02_00000000-0000-7000-8000-000000000001")
        self.assertEqual(issue["field"], "created_at")
        self.assertEqual(issue["source_path"], "data/raw/session.jsonl")
        self.assertEqual(issue["line_number"], 3)

    def test_to_dict_without_issues(self):
        report = self.create_report()

        result = report.to_dict()

        self.assertTrue(result["is_valid"])
        self.assertEqual(result["issues"], [])


if __name__ == "__main__":
    unittest.main()
