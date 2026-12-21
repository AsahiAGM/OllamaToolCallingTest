"""Unit tests for RecordFactory class.

Tests the following 11 scenarios:
1. R00-R04 records can be created
2. Generated record ID prefix matches the specified record type
3. Specified session ID is set in the record
4. All 8 common metadata items are present
5. Record-specific data from record_data is included
6. correction_of_record_id value is reflected when specified
7. correction_of_record_id is None when not specified
8. TypeError when record_data is not a dict
9. TypeError when session_id is not a str
10. ValueError when record_data contains common field keys
11. Exception from IdGenerator propagates for invalid record type
"""

import unittest

from learning_data.collection.record_factory import RecordFactory
from learning_data.collection.id_generator import IdGenerator


class TestRecordFactory(unittest.TestCase):
    """Test cases for RecordFactory."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        self.id_gen = IdGenerator()
        self.factory = RecordFactory(
            id_generator=self.id_gen,
            oca_version="1.0",
            collector_version="1.2.3",
            environment={"key": "value"},
        )

    # === 1. R00〜R04それぞれのRecordを生成できる ===
    def test_create_record_R00(self) -> None:
        """Test creating an R00 record."""
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data={"custom_field": "custom_value_00"},
        )
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("custom_field", result)

    def test_create_record_R01(self) -> None:
        """Test creating an R01 record."""
        result = self.factory.create_record(
            record_type="R01",
            session_id="test-session-001",
            record_data={"custom_field": "custom_value_01"},
        )
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("custom_field", result)

    def test_create_record_R02(self) -> None:
        """Test creating an R02 record."""
        result = self.factory.create_record(
            record_type="R02",
            session_id="test-session-001",
            record_data={"custom_field": "custom_value_02"},
        )
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("custom_field", result)

    def test_create_record_R03(self) -> None:
        """Test creating an R03 record."""
        result = self.factory.create_record(
            record_type="R03",
            session_id="test-session-001",
            record_data={"custom_field": "custom_value_03"},
        )
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("custom_field", result)

    def test_create_record_R04(self) -> None:
        """Test creating an R04 record."""
        result = self.factory.create_record(
            record_type="R04",
            session_id="test-session-001",
            record_data={"custom_field": "custom_value_04"},
        )
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("custom_field", result)

    # === 2. 生成されたRecord IDのPrefixが、指定したRecord Typeと一致する ===
    def test_record_id_prefix_R00(self) -> None:
        """Test R00 record ID has 'R00' prefix."""
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data={},
        )
        self.assertEqual(result["record_id"].split("_")[0], "R00")

    def test_record_id_prefix_R01(self) -> None:
        """Test R01 record ID has 'R01' prefix."""
        result = self.factory.create_record(
            record_type="R01",
            session_id="test-session-001",
            record_data={},
        )
        self.assertEqual(result["record_id"].split("_")[0], "R01")

    def test_record_id_prefix_R02(self) -> None:
        """Test R02 record ID has 'R02' prefix."""
        result = self.factory.create_record(
            record_type="R02",
            session_id="test-session-001",
            record_data={},
        )
        self.assertEqual(result["record_id"].split("_")[0], "R02")

    def test_record_id_prefix_R03(self) -> None:
        """Test R03 record ID has 'R03' prefix."""
        result = self.factory.create_record(
            record_type="R03",
            session_id="test-session-001",
            record_data={},
        )
        self.assertEqual(result["record_id"].split("_")[0], "R03")

    def test_record_id_prefix_R04(self) -> None:
        """Test R04 record ID has 'R04' prefix."""
        result = self.factory.create_record(
            record_type="R04",
            session_id="test-session-001",
            record_data={},
        )
        self.assertEqual(result["record_id"].split("_")[0], "R04")

    # === 3. 指定したSession IDがRecordに設定される ===
    def test_session_id_set(self) -> None:
        """Test that specified session ID is set in the record."""
        custom_session = "my-custom-session-12345"
        result = self.factory.create_record(
            record_type="R00",
            session_id=custom_session,
            record_data={},
        )
        self.assertEqual(result["session_id"], custom_session)

    # === 4. 共通メタデータ8項目がすべて含まれる ===
    def test_all_common_metadata_present(self) -> None:
        """Test that all 8 common metadata fields are present."""
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data={},
        )
        # Common fields should be: record_id, session_id, correction_of_record_id,
        # logical_schema_version, physical_schema_version, oca_version,
        # collector_version, environment
        self.assertIn("record_id", result)
        self.assertIn("session_id", result)
        self.assertIn("correction_of_record_id", result)
        self.assertIn("logical_schema_version", result)
        self.assertIn("physical_schema_version", result)
        self.assertIn("oca_version", result)
        self.assertIn("collector_version", result)
        self.assertIn("environment", result)

    # === 5. Record Type固有のデータがRecordに含まれる ===
    def test_record_data_included(self) -> None:
        """Test that record-specific data from record_data is included."""
        custom_data = {"field_a": "value_a", "field_b": 123, "field_c": True}
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data=custom_data,
        )
        self.assertEqual(result["field_a"], "value_a")
        self.assertEqual(result["field_b"], 123)
        self.assertEqual(result["field_c"], True)

    # === 6. `correction_of_record_id`に指定した値が反映される ===
    def test_correction_of_record_id_specified(self) -> None:
        """Test that specified correction_of_record_id is reflected."""
        correction_id = "CORR-12345-ABCDE"
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data={},
            correction_of_record_id=correction_id,
        )
        self.assertEqual(result["correction_of_record_id"], correction_id)

    # === 7. `correction_of_record_id`を省略した場合は`None`になる ===
    def test_correction_of_record_id_default_none(self) -> None:
        """Test that correction_of_record_id is None when not specified."""
        result = self.factory.create_record(
            record_type="R00",
            session_id="test-session-001",
            record_data={},
        )
        self.assertIsNone(result["correction_of_record_id"])

    # === 8. `record_data`がdict以外の場合は`TypeError`になる ===
    def test_record_data_not_dict_raises_type_error(self) -> None:
        """Test TypeError when record_data is not a dict."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data=["not", "a", "dict"],
            )

    def test_record_data_none_raises_type_error(self) -> None:
        """Test TypeError when record_data is None."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data=None,
            )

    def test_record_data_string_raises_type_error(self) -> None:
        """Test TypeError when record_data is a string."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data="invalid data",
            )

    # === 9. `session_id`がstr以外の場合は`TypeError`になる ===
    def test_session_id_not_str_raises_type_error(self) -> None:
        """Test TypeError when session_id is not a string."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type="R00",
                session_id=12345,
                record_data={},
            )

    def test_session_id_none_raises_type_error(self) -> None:
        """Test TypeError when session_id is None."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type="R00",
                session_id=None,
                record_data={},
            )

    # === 10. `record_data`に共通項目が含まれている場合は`ValueError`になる ===
    def test_record_data_with_common_keys_raises_value_error(self) -> None:
        """Test ValueError when record_data contains common field keys."""
        with self.assertRaises(ValueError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data={"record_id": "override-id"},
            )

    def test_record_data_with_session_id_key_raises_value_error(self) -> None:
        """Test ValueError when record_data contains session_id key."""
        with self.assertRaises(ValueError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data={"session_id": "override-session"},
            )

    def test_record_data_with_logical_schema_version_key_raises_value_error(self) -> None:
        """Test ValueError when record_data contains logical_schema_version key."""
        with self.assertRaises(ValueError):
            self.factory.create_record(
                record_type="R00",
                session_id="test-session-001",
                record_data={"logical_schema_version": "override"},
            )

    # === 11. 不正なRecord Typeを指定した場合、IdGeneratorから送出される例外が伝播する ===
    def test_invalid_record_type_raises_value_error(self) -> None:
        """Test that invalid record_type raises ValueError from IdGenerator."""
        with self.assertRaises(ValueError):
            self.factory.create_record(
                record_type="R99",  # Invalid type
                session_id="test-session-001",
                record_data={},
            )

    def test_invalid_record_type_string_raises_value_error(self) -> None:
        """Test that non-string record type raises TypeError."""
        with self.assertRaises(TypeError):
            self.factory.create_record(
                record_type=12345,  # Invalid type
                session_id="test-session-001",
                record_data={},
            )


if __name__ == "__main__":
    unittest.main()
