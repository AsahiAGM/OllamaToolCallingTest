from datetime import datetime
from typing import Any

from learning_data.validation.validation_report import (
    ValidationIssue,
    ValidationSeverity,
)


class LifecycleValidator:
    """Lifecycle Validator: 検証範囲は R00-R04 の通常レコードの生成数と時系列のみ"""

    # エラーコード定義
    LIFECYCLE_R00_COUNT_INVALID = "LIFECYCLE_R00_COUNT_INVALID"
    LIFECYCLE_R01_COUNT_INVALID = "LIFECYCLE_R01_COUNT_INVALID"
    LIFECYCLE_R04_COUNT_EXCEEDED = "LIFECYCLE_R04_COUNT_EXCEEDED"
    LIFECYCLE_COMPLETED_AT_MISSING = "LIFECYCLE_COMPLETED_AT_MISSING"
    LIFECYCLE_TIMESTAMP_ORDER_INVALID = "LIFECYCLE_TIMESTAMP_ORDER_INVALID"
    LIFECYCLE_INTERACTION_WITHOUT_START = "LIFECYCLE_INTERACTION_WITHOUT_START"

    def validate_records(
        self,
        records: list[dict[str, Any]],
    ) -> list[ValidationIssue]:
        """
        入力 Record を検証し、ライフサイクル違反を報告。

        Args:
            records: L1/L2 検証を通過した Record 群 (session_id でグループ化済みとは限らない)

        Returns:
            ValidationIssue のリスト (重複 Issue が防止された状態)
        """
        issues: list[ValidationIssue] = []

        # Session ごとに記録のマップを作成 (session_id キー)
        session_records_map: dict[str, list[dict[str, Any]]] = {}
        for record in records:
            session_id = record.get("session_id", "")
            if session_id not in session_records_map:
                session_records_map[session_id] = []
            session_records_map[session_id].append(record)

        # 各 Session の検証結果を収集 (重複 Issue 防止用集合は各 Session で個別管理)
        # レコード種別抽出関数
        def get_record_type(record: dict[str, Any]) -> str | None:
            """record_id から Record 種別を抽出 (R00, R01, R02, R03, R04 のみ)"""
            record_id = record.get("record_id", "")
            if not record_id or not record_id.startswith("R"):
                return None
            # 先頭の文字と数字を抽出 (例: "R00_<UUIDv7>" → "R00")
            try:
                # UUIDv7 の形式は長さ固定の文字列なので、先頭部分で分割
                parts = record_id.split("_", 1)
                if len(parts) == 2:
                    return parts[0]
                return record_id[:4].replace("R", "") if len(record_id) >= 4 else None
            except Exception:
                return None

        # Session ごとに検証処理を実装
        for session_id, session_record_list in session_records_map.items():
            # 通常 Record と修正版 Record に分類
            normal_records = [r for r in session_record_list if r.get("correction_of_record_id") is None]
            corrected_records = [r for r in session_record_list if r.get("correction_of_record_id") is not None]

            # 通常 Record の種別数を集計
            r00_count = sum(1 for r in normal_records if get_record_type(r) == "R00")
            r01_count = sum(1 for r in normal_records if get_record_type(r) == "R01")
            r02_count = sum(1 for r in normal_records if get_record_type(r) == "R02")
            r03_count = sum(1 for r in normal_records if get_record_type(r) == "R03")
            r04_count = sum(1 for r in normal_records if get_record_type(r) == "R04")

            # 生成数検証 (R00, R01 は常に 1、R02/R03 は任意、R04 は最大 1)
            # R00 の検証
            if r00_count != 1:
                issues.append(self._create_count_issue("R00", r00_count))
            
            # R01 の検証
            if r01_count != 1:
                issues.append(self._create_count_issue("R01", r01_count))
            
            # R04 の検証 (2 件以上はエラー)
            if r04_count > 1:
                for record in normal_records:
                    if get_record_type(record) == "R04":
                        issues.append(self._create_count_issue("R04", r04_count, record_id=record.get("record_id")))
            
            # Session 開始・終了日時の確認 (通常 R01 が 1 件存在する場合のみ)
            if r01_count == 1:
                r01_records = [r for r in normal_records if get_record_type(r) == "R01"]
                r01_record = r01_records[0]

                # R01.completed_at の検証
                completed_at = r01_record.get("completed_at")
                started_at = r01_record.get("started_at")

                if completed_at is None:
                    issues.append(self._create_completed_at_missing_issue(r01_record))
                
                # 開始日時と終了日時の比較 (両方とも有効な日時を持つ場合のみ)
                if started_at and completed_at:
                    try:
                        started_dt = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
                        completed_dt = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))

                        # R01.started_at <= R01.completed_at の検証
                        if started_dt > completed_dt:
                            issues.append(self._create_timestamp_order_issue(
                                record=r01_record, field="completed_at"
                            ))
                    except Exception:
                        # 日時の解析エラーがある場合は比較を実行せず、追加エラーは生成しない
                        pass

                # R00.created_at と Session 開始日時の比較
                r00_records = [r for r in normal_records if get_record_type(r) == "R00"]
                if r00_records and started_dt:
                    try:
                        r00_created_dt = datetime.fromisoformat(r00_records[0].get("created_at", "").replace("Z", "+00:00"))
                        if r00_created_dt > started_dt:
                            issues.append(self._create_timestamp_order_issue(
                                record=r00_records[0], field="created_at"
                            ))
                    except Exception:
                        pass

                # R02/R03 の日時検証 (R01.started_at と R01.completed_at がどちらも有効な場合のみ)
                if started_dt and completed_dt:
                    # R02 の検証
                    r02_records = [r for r in normal_records if get_record_type(r) == "R02"]
                    for r02 in r02_records:
                        try:
                            r02_created_dt = datetime.fromisoformat(r02.get("created_at", "").replace("Z", "+00:00"))
                            # R01.started_at <= R02.created_at <= R01.completed_at
                            if not (started_dt <= r02_created_dt <= completed_dt):
                                issues.append(self._create_timestamp_order_issue(
                                    record=r02, field="created_at"
                                ))
                        except Exception:
                            pass

                    # R03 の検証
                    r03_records = [r for r in normal_records if get_record_type(r) == "R03"]
                    for r03 in r03_records:
                        try:
                            r03_created_dt = datetime.fromisoformat(r03.get("created_at", "").replace("Z", "+00:00"))
                            # R01.started_at <= R03.created_at <= R01.completed_at
                            if not (started_dt <= r03_created_dt <= completed_dt):
                                issues.append(self._create_timestamp_order_issue(
                                    record=r03, field="created_at"
                                ))
                        except Exception:
                            pass

                    # R04 の日時検証 (R01.completed_at <= R04.evaluated_at)
                    r04_records = [r for r in normal_records if get_record_type(r) == "R04"]
                    for r04 in r04_records:
                        try:
                            r04_evaluated_dt = datetime.fromisoformat(r04.get("evaluated_at", "").replace("Z", "+00:00"))
                            # R01.completed_at <= R04.evaluated_at
                            if not (completed_dt <= r04_evaluated_dt):
                                issues.append(self._create_timestamp_order_issue(
                                    record=r04, field="evaluated_at"
                                ))
                        except Exception:
                            pass

                # Session 未成立 (started_at is None) で R02/R03 が存在する場合の検証
                if started_at is None:
                    r02_records = [r for r in normal_records if get_record_type(r) == "R02"]
                    r03_records = [r for r in normal_records if get_record_type(r) == "R03"]

                    # R02 と R03 の合計が存在する場合、エラーを 1 件だけ報告
                    if r02_records or r03_records:
                        issues.append(self._create_interaction_without_start_issue(
                            record=r02_records[0] if r02_records else r03_records[0]
                        ))

        return issues

    def _create_count_issue(
        self,
        record_type: str,
        actual_count: int,
        expected_count: int = None,
        record_id: str | None = None,
    ) -> ValidationIssue:
        """生成数違反の Issue を作成"""
        if record_type == "R00":
            message = f"通常 R00 が 1 件ではない (実際：{actual_count}件)"
        elif record_type == "R01":
            message = f"通常 R01 が 1 件ではない (実際：{actual_count}件)"
        elif record_type == "R04":
            message = f"通常 R04 が 2 件以上存在します (実際：{actual_count}件、許容範囲: 最大 1 件)"

        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=self.LIFECYCLE_R00_COUNT_INVALID if record_type == "R00" else \
                  self.LIFECYCLE_R01_COUNT_INVALID if record_type == "R01" else \
                  self.LIFECYCLE_R04_COUNT_EXCEEDED,
            message=message,
            record_id=record_id,
            field="record_id",
            source_path=None,
            line_number=None,
        )

    def _create_completed_at_missing_issue(self, record: dict[str, Any]) -> ValidationIssue:
        """R01.completed_at の欠落を報告"""
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=self.LIFECYCLE_COMPLETED_AT_MISSING,
            message="R01.completed_at が None です",
            record_id=record.get("record_id"),
            field="completed_at",
            source_path=None,
            line_number=None,
        )

    def _create_timestamp_order_issue(self, record: dict[str, Any], field: str) -> ValidationIssue:
        """時系列順序違反を報告"""
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=self.LIFECYCLE_TIMESTAMP_ORDER_INVALID,
            message=f"{field} の値が Session 実行期間外です",
            record_id=record.get("record_id"),
            field=field,
            source_path=None,
            line_number=None,
        )

    def _create_interaction_without_start_issue(self, record: dict[str, Any]) -> ValidationIssue:
        """Session 未成立で R02/R03 が存在するケースを報告"""
        return ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code=self.LIFECYCLE_INTERACTION_WITHOUT_START,
            message="Session 未成立 (R01.started_at は None) に通常 R02/R03 が存在します",
            record_id=record.get("record_id"),
            field="started_at",
            source_path=None,
            line_number=None,
        )