import unittest
from datetime import datetime, timedelta, timezone

from learning_data.validation.lifecycle_validator import LifecycleValidator


BASE_TIME = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
UNSET = object()


class TestLifecycleValidator(unittest.TestCase):

    def setUp(self):
        self.validator = LifecycleValidator()
        self.counter = 0

    def make_record(
        self,
        record_type,
        session_id="session-a",
        created_at=BASE_TIME,
        *,
        started_at=UNSET,
        completed_at=UNSET,
        evaluated_at=UNSET,
        correction_of_record_id=None,
    ):
        self.counter += 1

        record = {
            "record_id": f"{record_type}_{session_id}_{self.counter}",
            "session_id": session_id,
            "correction_of_record_id": correction_of_record_id,
            "created_at": created_at.isoformat(),
        }

        if record_type == "R01":
            actual_started_at = (
                created_at if started_at is UNSET else started_at
            )
            actual_completed_at = (
                created_at + timedelta(hours=2)
                if completed_at is UNSET
                else completed_at
            )

            record["started_at"] = (
                actual_started_at.isoformat()
                if isinstance(actual_started_at, datetime)
                else actual_started_at
            )
            record["completed_at"] = (
                actual_completed_at.isoformat()
                if isinstance(actual_completed_at, datetime)
                else actual_completed_at
            )

        if record_type == "R04":
            actual_evaluated_at = (
                created_at if evaluated_at is UNSET else evaluated_at
            )
            record["evaluated_at"] = (
                actual_evaluated_at.isoformat()
                if isinstance(actual_evaluated_at, datetime)
                else actual_evaluated_at
            )

        return record

    @staticmethod
    def codes(issues):
        return [issue.code for issue in issues]

    def valid_session(self, session_id="session-a"):
        return [
            self.make_record("R00", session_id),
            self.make_record(
                "R01",
                session_id,
                BASE_TIME + timedelta(minutes=10),
            ),
        ]

    def test_001_normal_session_without_interactions(self):
        issues = self.validator.validate_records(self.valid_session())
        self.assertEqual(issues, [])

    def test_002_missing_r00(self):
        records = [
            self.make_record("R01"),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_R00_COUNT_INVALID",
            self.codes(issues),
        )

    def test_003_duplicate_r00(self):
        records = [
            self.make_record("R00"),
            self.make_record("R00"),
            self.make_record("R01"),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_R00_COUNT_INVALID",
            self.codes(issues),
        )

    def test_004_missing_r01(self):
        records = [
            self.make_record("R00"),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_R01_COUNT_INVALID",
            self.codes(issues),
        )

    def test_005_duplicate_r01(self):
        records = [
            self.make_record("R00"),
            self.make_record("R01"),
            self.make_record("R01"),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_R01_COUNT_INVALID",
            self.codes(issues),
        )

    def test_006_zero_r04_is_valid(self):
        issues = self.validator.validate_records(self.valid_session())
        self.assertNotIn(
            "LIFECYCLE_R04_COUNT_EXCEEDED",
            self.codes(issues),
        )

    def test_007_one_r04_is_valid(self):
        records = self.valid_session()
        records.append(
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=3),
            )
        )
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_008_multiple_r04(self):
        records = self.valid_session()
        records.extend([
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=3),
            ),
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=4),
            ),
        ])
        issues = self.validator.validate_records(records)
        count_issues = [
            issue for issue in issues
            if issue.code == "LIFECYCLE_R04_COUNT_EXCEEDED"
        ]
        self.assertEqual(len(count_issues), 2)

    def test_009_completed_at_missing(self):
        records = [
            self.make_record("R00"),
            self.make_record("R01", completed_at=None),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_COMPLETED_AT_MISSING",
            self.codes(issues),
        )

    def test_010_started_after_completed(self):
        records = [
            self.make_record("R00"),
            self.make_record(
                "R01",
                started_at=BASE_TIME + timedelta(hours=3),
                completed_at=BASE_TIME + timedelta(hours=2),
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_TIMESTAMP_ORDER_INVALID",
            self.codes(issues),
        )

    def test_011_r00_created_after_session_start(self):
        records = [
            self.make_record(
                "R00",
                created_at=BASE_TIME + timedelta(hours=2),
            ),
            self.make_record(
                "R01",
                started_at=BASE_TIME + timedelta(hours=1),
                completed_at=BASE_TIME + timedelta(hours=3),
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_TIMESTAMP_ORDER_INVALID",
            self.codes(issues),
        )

    def test_012_r02_before_session_start(self):
        records = self.valid_session()
        records.append(
            self.make_record(
                "R02",
                created_at=BASE_TIME - timedelta(minutes=1),
            )
        )
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_TIMESTAMP_ORDER_INVALID",
            self.codes(issues),
        )

    def test_013_r02_after_session_completion(self):
        records = self.valid_session()
        records.append(
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(hours=3),
            )
        )
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_TIMESTAMP_ORDER_INVALID",
            self.codes(issues),
        )

    def test_014_r03_at_session_boundaries(self):
        records = [
            self.make_record("R00"),
            self.make_record(
                "R01",
                created_at=BASE_TIME,
                started_at=BASE_TIME,
                completed_at=BASE_TIME + timedelta(hours=2),
            ),
            self.make_record(
                "R03",
                created_at=BASE_TIME,
            ),
            self.make_record(
                "R03",
                created_at=BASE_TIME + timedelta(hours=2),
            ),
        ]

        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_015_r04_before_completion(self):
        records = self.valid_session()
        records.append(
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=1),
                evaluated_at=BASE_TIME + timedelta(hours=1),
            )
        )
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_TIMESTAMP_ORDER_INVALID",
            self.codes(issues),
        )

    def test_016_r04_after_completion(self):
        records = self.valid_session()
        records.append(
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=3),
                evaluated_at=BASE_TIME + timedelta(hours=3),
            )
        )
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_017_interaction_without_session_start(self):
        records = [
            self.make_record("R00"),
            self.make_record("R01", started_at=None),
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(hours=1),
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn(
            "LIFECYCLE_INTERACTION_WITHOUT_START",
            self.codes(issues),
        )

    def test_018_no_interaction_without_session_start_is_valid(self):
        records = [
            self.make_record("R00"),
            self.make_record("R01", started_at=None),
        ]
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_019_corrected_records_are_excluded(self):
        records = self.valid_session()
        records.extend([
            self.make_record(
                "R00",
                created_at=BASE_TIME + timedelta(days=1),
                correction_of_record_id="R00_original",
            ),
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(days=1),
                correction_of_record_id="R02_original",
            ),
        ])
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_020_sessions_are_independent(self):
        records = [
            self.make_record("R00", "session-a"),
            self.make_record(
                "R01",
                "session-a",
                BASE_TIME + timedelta(minutes=10),
            ),
            self.make_record("R01", "session-b"),
        ]
        issues = self.validator.validate_records(records)

        self.assertEqual(len(issues), 1)
        self.assertEqual(
            issues[0].code,
            "LIFECYCLE_R00_COUNT_INVALID",
        )

    def test_021_input_order_does_not_affect_validation(self):
        records = [
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(hours=1),
            ),
            self.make_record(
                "R03",
                created_at=BASE_TIME + timedelta(hours=2),
            ),
            self.make_record("R00"),
            self.make_record(
                "R01",
                created_at=BASE_TIME + timedelta(minutes=10),
            ),
            self.make_record(
                "R04",
                created_at=BASE_TIME + timedelta(hours=3),
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_022_invalid_timestamp_is_not_compared(self):
        records = [
            self.make_record("R00"),
            self.make_record("R01"),
            {
                "record_id": "R02_invalid",
                "session_id": "session-a",
                "correction_of_record_id": None,
                "created_at": "invalid-timestamp",
            },
        ]
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_023_multiple_interactions_inside_session(self):
        records = self.valid_session()
        records.extend([
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(minutes=30),
            ),
            self.make_record(
                "R03",
                created_at=BASE_TIME + timedelta(hours=1),
            ),
            self.make_record(
                "R02",
                created_at=BASE_TIME + timedelta(hours=1, minutes=30),
            ),
        ])
        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])

    def test_024_timezone_offsets_are_compared_correctly(self):
        start = datetime.fromisoformat("2026-12-23T10:00:00+00:00")
        completion = datetime.fromisoformat("2026-12-23T13:00:00+00:00")
        interaction = datetime.fromisoformat("2026-12-23T12:00:00+02:00")

        records = [
            self.make_record("R00", created_at=start),
            self.make_record(
                "R01",
                created_at=start,
                started_at=start,
                completed_at=completion,
            ),
            self.make_record("R02", created_at=interaction),
        ]

        issues = self.validator.validate_records(records)
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()