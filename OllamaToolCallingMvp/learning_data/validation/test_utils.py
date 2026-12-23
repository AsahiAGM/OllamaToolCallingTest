"""テスト用レコードの生成 utilities。

実際のスキーマ（raw_data.schema.json）に基づいて、検証に使える有効なテストレコードを生成する関数を提供します。
"""


def generate_valid_test_record():
    """実際のスキーマに基づき、有効な R00〜R04 レコード全体を返す。

    Returns:
        dict: 全ての Section（R00-R04）を含み、すべての必須フィールドが満たされているテストレコード。
    """
    from learning_data.schemas.physical.v1_0_0.raw_data import RawDataSchema
    
    schema = RawDataSchema()
    fields = {
        "record_id": "test-018f0f2a-7b3c-7abc-8def-0123456789ab",
        "session_id": "018f0f2a-7b3c-7abc-8def-0123456789ab",
        "correction_of_record_id": None,
        "logical_schema_version": "1.8",
        "physical_schema_version": "1.0.0",
        "oca_version": "test-oca",
        "collector_version": "test-collector",
        "environment": {},
        
        # R00 必須フィールド
        "created_at": "2026-12-23T12:00:00Z",
        "learning_mode": "ResultOnly",
        "initial_request": "Create a test file.",
        "pre_session_interactions": [],
        "confirmed_prompt": None,
        
        # R01 必須フィールド  
        "status": "Completed",
        "started_at": "2026-12-23T12:00:00Z",
        "completed_at": "2026-12-23T12:01:00Z",
        "interruption_reason": None,
        "baseline_commit_sha": None,
        "final_commit_sha": None,
        
        # R02 必須フィールド
        "previous_record_id": None,
        "source_response_record_id": None,
        "request_messages": [],
        "tool_definitions": [],
        "response": {},
        "tool_results": [],
        "tool_errors": [],
        "intermediate_evaluation": None,
        
        # R03 必須フィールド
        "requirements": [],
        "constraints": [],
        "tasks": [],
        "assumptions": [],
        "ambiguities": [],
        
        # R04 必須フィールド
        "result": "Pass",
        "evaluation_criteria_version": "1.0",
        "evaluated_at": "2026-12-23T12:01:30Z",
        "comments": None,
        "evaluator": "User",
    }
    
    return fields
