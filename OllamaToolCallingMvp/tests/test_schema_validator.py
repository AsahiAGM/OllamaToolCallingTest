import json
import tempfile
import unittest

from learning_data.validation.schema_validator import SchemaValidator
from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationSeverity,
)


class TestSchemaValidator(unittest.TestCase):
    def setUp(self) -> None:
        self.test_schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": ["record_id", "created_at", "details"],
            "properties": {
                "record_id": {
                    "type": "string"
                },
                "created_at": {
                    "type": "string",
                    "format": "date-time"
                },
                "details": {
                    "type": "object",
                    "required": ["count"],
                    "properties": {
                        "count": {
                            "type": "integer"
                        }
                    }
                }
            }
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            schema_path = f"{tmpdir}/schema.json"
            with open(schema_path, 'w', encoding='utf-8') as f:
                json.dump(self.test_schema, f)
            self.validator = SchemaValidator(schema_path)

    # def tearDown(self) -> None:
        # テンポラリディレクトリは自動的に後片付けされる（with 文のコンテキストマネージャが処理）

    def test_valid_record_returns_empty_issues(self) -> None:
        """Test 1：正常な Record は空のエラーリストを返す"""
        record = {
            "record_id": "record-001",
            "created_at": "2026-12-23T12:00:00Z",
            "details": {
                "count": 3
            }
        }

        issues = self.validator.validate_record(record)

        # 戻り値はリスト
        self.assertIsInstance(issues, list)
        
        # リストは空
        self.assertEqual(issues, [])

    def test_multiple_validation_errors_are_all_returned(self) -> None:
        """Test 2：複数の検証エラーをすべて取得する"""
        record = {
            "record_id": "record-002",
            "created_at": "invalid-date",
            "details": {
                "count": "three"
            }
        }

        issues = self.validator.validate_record(
            record,
            source_path="data/raw/test.jsonl",
            line_number=5,
        )

        # エラーは 2 件取得される
        self.assertEqual(len(issues), 2)

        # 片方は created_at の date-time 形式違反
        # もう片方は details.count の integer 型違反
        
        # field の集合が {"created_at", "details.count"} であることを確認
        fields = {issue.field for issue in issues}
        self.assertEqual(fields, {"created_at", "details.count"})

        # すべてのエラーで severity が ValidationSeverity.ERROR であること
        for issue in issues:
            self.assertEqual(issue.severity, ValidationSeverity.ERROR)

        # すべてのエラーで code が "SCHEMA_VALIDATION_ERROR" であること
        for issue in issues:
            self.assertEqual(issue.code, "SCHEMA_VALIDATION_ERROR")

        # すべてのエラーで record_id が "record-002" であること
        for issue in issues:
            self.assertEqual(issue.record_id, "record-002")

        # すべてのエラーで source_path が "data/raw/test.jsonl" であること
        for issue in issues:
            self.assertEqual(issue.source_path, "data/raw/test.jsonl")

        # すべてのエラーで line_number が 5 であること
        for issue in issues:
            self.assertEqual(issue.line_number, 5)

        # message は空文字列ではないこと
        for issue in issues:
            self.assertNotEqual(issue.message, "")

    def test_invalid_record_type_returns_error_with_none_record_id(self) -> None:
        """Test 3：Record全体の型が不正な場合"""
        record = []

        issues = self.validator.validate_record(record)

        # エラーが1件以上返る
        self.assertGreaterEqual(len(issues), 1)

        # 返された各エラーの record_id は None であること
        for issue in issues:
            self.assertIsNone(issue.record_id)

        # ルートレベルのエラーなので field は None であること
        for issue in issues:
            self.assertIsNone(issue.field)

        # severity が ValidationSeverity.ERROR であること
        for issue in issues:
            self.assertEqual(issue.severity, ValidationSeverity.ERROR)

    def test_record_id_not_string_returns_error_with_none_record_id(self) -> None:
        """Test 4：record_id が文字列以外の場合"""
        record = {
            "record_id": 123,
            "created_at": "2026-12-23T12:00:00Z",
            "details": {
                "count": 3
            }
        }

        issues = self.validator.validate_record(record)

        # エラーが返る（record_id の型違反）
        self.assertGreaterEqual(len(issues), 1)

        # エラーの field は "record_id" であること
        for issue in issues:
            if issue.field == "record_id":
                # この問題のエラーは必ず存在する
                pass
            elif issue.record_id is None and issue.code == "SCHEMA_VALIDATION_ERROR":
                # record_id が文字列でない場合、エラーの record_id は None
                self.assertEqual(issue.record_id, None)

        # エラーの中で field が "record_id" 且つ record_id が None のものを確認
        record_id_errors = [
            issue for issue in issues 
            if issue.field == "record_id" and issue.record_id is None
        ]
        self.assertGreaterEqual(len(record_id_errors), 1)

    def test_error_metadata_correctly_set(self) -> None:
        """Test 5：各エラーのメタデータが正しく設定される"""
        record = {
            "record_id": "record-003",
            "created_at": "not-a-date",
            "details": {
                "count": -1.5  # 整数でないため誤り（float）
            }
        }

        issues = self.validator.validate_record(
            record,
            source_path="data/sample.jsonl",
            line_number=10,
        )

        # ValidationIssue の各属性が正しく設定されることを確認
        
        for issue in issues:
            # severity が ValidationSeverity.ERROR であること
            self.assertEqual(issue.severity, ValidationSeverity.ERROR)
            
            # code が "SCHEMA_VALIDATION_ERROR" であること
            self.assertEqual(issue.code, "SCHEMA_VALIDATION_ERROR")
            
            # record_id が元 Record の ID と一致すること
            if issue.record_id is None:
                # 型エラーで文字列でない場合、record_id は None
                pass
            else:
                self.assertEqual(issue.record_id, "record-003")
            
            # source_path が呼び出し時の引数と一致すること
            self.assertEqual(issue.source_path, "data/sample.jsonl")
            
            # line_number が呼び出し時の引数と一致すること
            self.assertEqual(issue.line_number, 10)
            
            # message が空ではない文字列であること
            self.assertIsInstance(issue.message, str)
            self.assertNotEqual(issue.message, "")

            # issueが空
            self.assertEqual(len(issues), 2)


    def test_valid_r00_record_with_actual_schema_returns_empty_issues(self) -> None:
        """Test 6：R00 の正常 Record は空のエラーリストを返す"""
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parents[1]
        schema_path = (
            project_root
            / "learning_data"
            / "schemas"
            / "physical"
            / "v1.0.0"
            / "raw_data.schema.json"
        )
        
        validator = SchemaValidator(schema_path)
        
        common_fields = {
            "record_id": "R00_018f0f2a-7b3c-7abc-8def-0123456789ab",
            "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
            "correction_of_record_id": None,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": "test-oca",
            "collector_version": "test-collector",
            "environment": {}
        }
        
        r00_record = {
            **common_fields,
            "created_at": "2026-12-23T12:00:00Z",
            "learning_mode": "ResultOnly",
            "initial_request": "Create a test file.",
            "pre_session_interactions": [],
            "confirmed_prompt": None
        }
        
        issues = validator.validate_record(r00_record)
        
        # 戻り値はリスト
        self.assertIsInstance(issues, list)
        
        # リストは空
        self.assertEqual(issues, [])

    def test_valid_r01_record_with_actual_schema_returns_empty_issues(self) -> None:
        """Test 7：R01 の正常 Record は空のエラーリストを返す"""
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parents[1]
        schema_path = (
            project_root
            / "learning_data"
            / "schemas"
            / "physical"
            / "v1.0.0"
            / "raw_data.schema.json"
        )
        
        validator = SchemaValidator(schema_path)
        
        common_fields = {
            "record_id": "R01_018f0f2a-7b3c-7abc-8def-0123456789ab",
            "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
            "correction_of_record_id": None,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": "test-oca",
            "collector_version": "test-collector",
            "environment": {}
        }
        
        r01_record = {
            **common_fields,
            "status": "Completed",
            "started_at": "2026-12-23T12:00:00Z",
            "completed_at": "2026-12-23T12:01:00Z",
            "interruption_reason": None,
            "baseline_commit_sha": None,
            "final_commit_sha": None
        }
        
        issues = validator.validate_record(r01_record)
        
        # 戻り値は空のリスト
        self.assertEqual(issues, [])

    def test_valid_r02_record_with_actual_schema_returns_empty_issues(self) -> None:
        """Test 8：R02 の正常 Record は空のエラーリストを返す"""
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parents[1]
        schema_path = (
            project_root
            / "learning_data"
            / "schemas"
            / "physical"
            / "v1.0.0"
            / "raw_data.schema.json"
        )
        
        validator = SchemaValidator(schema_path)
        
        common_fields = {
            "record_id": "R02_018f0f2a-7b3c-7abc-8def-0123456789ab",
            "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
            "correction_of_record_id": None,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": "test-oca",
            "collector_version": "test-collector",
            "environment": {}
        }
        
        r02_record = {
            **common_fields,
            "previous_record_id": None,
            "created_at": "2026-12-23T12:00:00Z",
            "request_messages": [],
            "tool_definitions": [],
            "response": {},
            "tool_results": [],
            "tool_errors": [],
            "intermediate_evaluation": None
        }
        
        issues = validator.validate_record(r02_record)
        
        # 戻り値は空のリスト
        self.assertEqual(issues, [])

    def test_valid_r03_record_with_actual_schema_returns_empty_issues(self) -> None:
        """Test 9：R03 の正常 Record は空のエラーリストを返す"""
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parents[1]
        schema_path = (
            project_root
            / "learning_data"
            / "schemas"
            / "physical"
            / "v1.0.0"
            / "raw_data.schema.json"
        )
        
        validator = SchemaValidator(schema_path)
        
        common_fields = {
            "record_id": "R03_018f0f2a-7b3c-7abc-8def-0123456789ab",
            "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
            "correction_of_record_id": None,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": "test-oca",
            "collector_version": "test-collector",
            "environment": {}
        }
        
        r03_record = {
            **common_fields,
            "previous_record_id": None,
            "source_response_record_id": None,
            "created_at": "2026-12-23T12:00:00Z",
            "requirements": [],
            "constraints": [],
            "tasks": [],
            "assumptions": [],
            "ambiguities": [],
            "intermediate_evaluation": None
        }
        
        issues = validator.validate_record(r03_record)
        
        # 戻り値は空のリスト
        self.assertEqual(issues, [])

    def test_valid_r04_record_with_actual_schema_returns_empty_issues(self) -> None:
        """Test 10：R04 の正常 Record は空のエラーリストを返す"""
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parents[1]
        schema_path = (
            project_root
            / "learning_data"
            / "schemas"
            / "physical"
            / "v1.0.0"
            / "raw_data.schema.json"
        )
        
        validator = SchemaValidator(schema_path)
        
        common_fields = {
            "record_id": "R04_018f0f2a-7b3c-7abc-8def-0123456789ab",
            "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
            "correction_of_record_id": None,
            "logical_schema_version": "1.8",
            "physical_schema_version": "1.0.0",
            "oca_version": "test-oca",
            "collector_version": "test-collector",
            "environment": {}
        }
        
        r04_record = {
            **common_fields,
            "result": "Pass",
            "evaluation_criteria_version": "1.0",
            "evaluated_at": "2026-12-23T12:00:00Z",
            "comments": None,
            "evaluator": "User"
        }
        
        issues = validator.validate_record(r04_record)
        
        # 戻り値は空のリスト
        self.assertEqual(issues, [])
