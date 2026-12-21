import json
import tempfile
import unittest

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from learning_data.collection.id_generator import IdGenerator
from learning_data.collection.record_factory import RecordFactory
from learning_data.collection.data_collector import DataCollector


class TestSessionCollectionIntegration(unittest.TestCase):

    def test_create_save_and_load_dummy_session(self):
        # 1. IdGenerator and RecordFactory
        id_generator = IdGenerator()

        record_factory = RecordFactory(
            id_generator=id_generator,
            oca_version="test-oca",
            collector_version="test-collector",
            environment={},
        )

        # 2. Generate one Session ID
        session_id = id_generator.generate_session_id()

        timestamp = datetime.now(timezone.utc).isoformat()

        # 3. Create R00
        record_r00 = record_factory.create_record(
            record_type="R00",
            session_id=session_id,
            record_data={
                "created_at": timestamp,
                "learning_mode": "ResultOnly",
                "initial_request": "Create a dummy file for integration testing.",
                "pre_session_interactions": [],
                "confirmed_prompt": None,
            },
        )

        # 4. Create R01
        record_r01 = record_factory.create_record(
            record_type="R01",
            session_id=session_id,
            record_data={
                "status": "Completed",
                "started_at": timestamp,
                "completed_at": timestamp,
                "interruption_reason": None,
                "baseline_commit_sha": None,
                "final_commit_sha": None,
            },
        )

        # 5. Create R02
        record_r02 = record_factory.create_record(
            record_type="R02",
            session_id=session_id,
            record_data={
                "previous_record_id": None,
                "created_at": timestamp,
                "request_messages": [
                    {
                        "role": "user",
                        "content": "Create a dummy file for integration testing.",
                    }
                ],
                "tool_definitions": [],
                "response": {
                    "content": "Dummy response.",
                    "tool_calls": None,
                    "thinking": None,
                },
                "tool_results": [],
                "tool_errors": [],
                "intermediate_evaluation": None,
            },
        )

        # 6. Create R03
        record_r03 = record_factory.create_record(
            record_type="R03",
            session_id=session_id,
            record_data={
                "previous_record_id": record_r02["record_id"],
                "source_response_record_id": record_r02["record_id"],
                "created_at": timestamp,
                "requirements": [
                    {
                        "id": "REQ-001",
                        "description": "Create a dummy file.",
                    }
                ],
                "constraints": [],
                "tasks": [
                    {
                        "id": "TASK-001",
                        "description": "Create the dummy file.",
                    }
                ],
                "assumptions": [],
                "ambiguities": [],
                "intermediate_evaluation": None,
            },
        )

        # 7. Create R04
        record_r04 = record_factory.create_record(
            record_type="R04",
            session_id=session_id,
            record_data={
                "result": "Pass",
                "evaluation_criteria_version": "1.0",
                "evaluated_at": timestamp,
                "comments": "Dummy integration test passed.",
                "evaluator": "User",
            },
        )

        # 8. Collect Records in the required order
        records = [
            record_r00,
            record_r01,
            record_r02,
            record_r03,
            record_r04,
        ]

        expected_record_types = ["R00", "R01", "R02", "R03", "R04"]

        # 9. Verify Record count and order
        self.assertEqual(len(records), 5)

        actual_record_types = [
            record["record_id"].split("_", 1)[0]
            for record in records
        ]

        self.assertEqual(actual_record_types, expected_record_types)

        # 10. Verify Record ID uniqueness
        record_ids = [
            record["record_id"]
            for record in records
        ]

        self.assertEqual(len(record_ids), len(set(record_ids)))

        # 11. Verify Record ID prefixes and UUIDv7
        for record, expected_type in zip(records, expected_record_types):
            record_id = record["record_id"]
            record_type, uuid_part = record_id.split("_", 1)

            self.assertEqual(record_type, expected_type)
            self.assertEqual(UUID(uuid_part).version, 7)

        # 12. Verify Session ID UUIDv7
        self.assertEqual(UUID(session_id).version, 7)

        # 13. Verify all Records belong to the same Session
        for record in records:
            self.assertEqual(record["session_id"], session_id)

        # 14. Verify common fields
        common_fields = [
            "record_id",
            "session_id",
            "correction_of_record_id",
            "logical_schema_version",
            "physical_schema_version",
            "oca_version",
            "collector_version",
            "environment",
        ]

        for record in records:
            for field in common_fields:
                self.assertIn(field, record)

            self.assertIsNone(record["correction_of_record_id"])
            self.assertEqual(record["logical_schema_version"], "1.8")
            self.assertEqual(record["physical_schema_version"], "1.0.0")
            self.assertEqual(record["oca_version"], "test-oca")
            self.assertEqual(record["collector_version"], "test-collector")
            self.assertEqual(record["environment"], {})

        # 15. Verify R03 references R02
        self.assertEqual(
            record_r03["previous_record_id"],
            record_r02["record_id"],
        )

        self.assertEqual(
            record_r03["source_response_record_id"],
            record_r02["record_id"],
        )

        # 16. Save all Records to one JSONL file
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "dummy_session.jsonl"

            collector = DataCollector(output_path)

            for record in records:
                collector.append_record(record)

            # 17. Verify file existence
            self.assertTrue(output_path.exists())
            self.assertTrue(output_path.is_file())

            # 18. Read raw bytes and verify newline format
            raw_data = output_path.read_bytes()

            self.assertGreater(len(raw_data), 0)
            self.assertTrue(raw_data.endswith(b"\n"))
            self.assertNotIn(b"\r\n", raw_data)

            # Each Record must occupy exactly one line.
            self.assertEqual(raw_data.count(b"\n"), len(records))

            raw_lines = raw_data.splitlines(keepends=True)

            self.assertEqual(len(raw_lines), len(records))

            for line in raw_lines:
                self.assertTrue(line.endswith(b"\n"))
                self.assertFalse(line.endswith(b"\r\n"))

            # 19. Decode UTF-8 and verify JSONL structure
            decoded_text = raw_data.decode("utf-8")

            text_lines = decoded_text.splitlines()

            self.assertEqual(len(text_lines), len(records))

            loaded_records = []

            for line in text_lines:
                loaded_records.append(json.loads(line))

            # 20. Verify loaded Record count and order
            self.assertEqual(len(loaded_records), 5)

            loaded_record_types = [
                record["record_id"].split("_", 1)[0]
                for record in loaded_records
            ]

            self.assertEqual(
                loaded_record_types,
                expected_record_types,
            )

            # 21. Verify loaded Records exactly match original Records
            self.assertEqual(loaded_records, records)

            # 22. Verify Session ID consistency after loading
            for record in loaded_records:
                self.assertEqual(record["session_id"], session_id)

            # 23. Verify R03 references R02 after loading
            loaded_record_r02 = loaded_records[2]
            loaded_record_r03 = loaded_records[3]

            self.assertEqual(
                loaded_record_r03["previous_record_id"],
                loaded_record_r02["record_id"],
            )

            self.assertEqual(
                loaded_record_r03["source_response_record_id"],
                loaded_record_r02["record_id"],
            )


if __name__ == "__main__":
    unittest.main()
