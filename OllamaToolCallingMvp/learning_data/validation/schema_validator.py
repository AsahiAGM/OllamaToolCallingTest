import json
from pathlib import Path
from typing import Any

import jsonschema

from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationSeverity,
)


class SchemaValidator:
    def __init__(self, schema_path: str | Path) -> None:
        """Schema Validator コンストラクタ。"""
        # スキーマファイルを UTF-8 で読み込む
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = json.load(f)
        
        # スキーマ自身を検証
        jsonschema.Draft202012Validator.check_schema(schema)
        
        # Validator を生成して保持する
        self.validator = jsonschema.Draft202012Validator(
            schema,
            format_checker=jsonschema.FormatChecker(),
        )

    def validate_record(
        self,
        record: Any,
        source_path: str | None = None,
        line_number: int | None = None,
    ) -> list[ValidationIssue]:
        """Record の検証を行う。"""
        issues = []
        
        # iter_errors ですべてのエラーを取得
        for error in self.validator.iter_errors(record):
            # ValidationIssue に変換
            issue = ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="SCHEMA_VALIDATION_ERROR",
                message=error.message,
                record_id=self._extract_record_id(record),
                field=self._generate_field(error.absolute_path),
                source_path=source_path,
                line_number=line_number,
            )
            issues.append(issue)
        
        return issues
    
    def _extract_record_id(self, record: Any) -> str | None:
        """元の Record から record_id を抽出する。"""
        if not isinstance(record, dict):
            return None
        
        record_id = record.get("record_id")
        if isinstance(record_id, str):
            return record_id
        
        return None
    
    def _generate_field(self, absolute_path: list[Any]) -> str | None:
        """ValidationError.absolute_path を文字列に変換する。
        
        jsonschemaのValidationError.absolute_pathはdequeとして提供されます。
        今回の実装は反復処理と真偽値判定だけなので、実行時に直ちに問題になるものではありません。
        ただし、型注釈は実際の値の型と一致していません。
        """
        if not absolute_path:
            return None
        
        # 各要素を文字列化し、. で結合
        field_str = ".".join(str(path) for path in absolute_path)
        return field_str
