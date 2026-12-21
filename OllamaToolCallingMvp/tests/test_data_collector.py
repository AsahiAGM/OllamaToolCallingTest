import json
import math
import tempfile
from pathlib import Path

import unittest

from data_collector import DataCollector


class TestDataCollector(unittest.TestCase):
    """DataCollector のユニットテスト"""

    def setUp(self):
        """各テスト前に一時ディレクトリを準備する"""
        self.temp_dir = None

    def tearDown(self):
        """各テスト後に一時ディレクトリを破棄する"""
        if self.temp_dir is not None:
            import shutil
            shutil.rmtree(self.temp_dir)

    # =========================================================================
    # 正常系
    # =========================================================================

    def test_01_file_creation_on_nonexistent_path(self):
        """Test 01：ファイルの新規作成

        存在しないファイルパスを指定し、有効な dict を追記する。
        ファイルが新規に作成され、内容が入力 Record と一致することを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "record_id": "R00_test",
                "session_id": "session_test",
                "message": "hello",
            }

            collector.append_record(record)

            # ファイルが存在することを確認
            self.assertTrue(output_path.exists())

            # ファイルの内容を UTF-8 で読み取る
            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            # 1 Record が保存されていること、且つ末尾に改行があることを確認
            lines = content.strip().splitlines()
            self.assertEqual(len(lines), 1)

            # JSON として解析し、入力が正しく保持されたことを確認
            loaded_record = json.loads(lines[0])
            self.assertEqual(loaded_record, record)

    def test_02_automatic_parent_directory_creation(self):
        """Test 02：親ディレクトリの自動作成

        存在しない複数階層のディレクトリ配下を保存先に指定し、
        追記実行時に親ディレクトリが自動作成されることを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # 複数階層のパスを指定
            output_path = Path(temp_dir) / "a" / "b" / "c" / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "record_id": "R00_test",
                "session_id": "session_test2",
                "message": "hello from deep path",
            }

            collector.append_record(record)

            # ファイルが作成されたこと、且つ記録内容が正しいことを確認
            self.assertTrue(output_path.exists())

            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            loaded_record = json.loads(content.strip())
            self.assertEqual(loaded_record, record)

    def test_03_one_record_per_line(self):
        """Test 03：1 Record が 1 行で保存される

        1 Record を追記した際、ファイルの行数が 1 であり、
        1 行全体が有効な JSON オブジェクトであることを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "record_id": "R00_test",
                "session_id": "session_test3",
                "message": "hello",
            }

            collector.append_record(record)

            # ファイルの行数が 1 であること
            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            lines = content.strip().splitlines()
            self.assertEqual(len(lines), 1)

            # 1 行が有効な JSON オブジェクトであること
            loaded_record = json.loads(lines[0])

            # 入力が正しく保持されたことを確認
            self.assertEqual(loaded_record, record)

    def test_04_json_roundtrip_with_various_types(self):
        """Test 04：JSONとしての読み戻し

        文字列、整数、浮動小数点数、真偽値、None、リスト、ネストした dict
        を含む Record を保存し、json.loads() で解析して入力が一致することを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "string": "hello",
                "integer": 42,
                "float": 3.14,
                "bool_true": True,
                "bool_false": False,
                "none_value": None,
                "list": [1, "two", 3.0],
                "nested_dict": {
                    "level1": {
                        "level2": {
                            "value": "deep"
                        }
                    }
                },
            }

            collector.append_record(record)

            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            loaded_record = json.loads(content.strip())

            # 各フィールドが一致することを確認
            self.assertEqual(loaded_record["string"], record["string"])
            self.assertEqual(loaded_record["integer"], record["integer"])
            self.assertEqual(loaded_record["float"], record["float"])
            self.assertEqual(loaded_record["bool_true"], record["bool_true"])
            self.assertEqual(loaded_record["bool_false"], record["bool_false"])
            self.assertIsNone(loaded_record["none_value"])
            self.assertEqual(loaded_record["list"], record["list"])
            self.assertEqual(loaded_record["nested_dict"], record["nested_dict"])

    def test_05_unicode_string_storage(self):
        """Test 05：Unicode文字列の保存

        日本語などの Unicode 文字を含む Record を UTF-8 で保存し、
        ensure_ascii=False により文字化けしていないことを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "message": "日本語の保存テスト",
                "english": "JSONL test",
                "symbol": "こんにちは",
            }

            collector.append_record(record)

            # ファイルを UTF-8 で読み取り、文字化けしていないことを確認
            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            # 日本語文字が含まれていることを確認（エスケープされていない）
            self.assertIn("日本語の保存テスト", content)
            self.assertIn("こんにちは", content)

            # JSON として読み戻して内容が一致することを確認
            loaded_record = json.loads(content.strip())
            self.assertEqual(loaded_record, record)

    def test_06_multiple_records_consecutive_append(self):
        """Test 06：複数 Record の連続追記

        同じ DataCollector インスタンスを使って 3 件の Record を順に追記し、
        ファイルが 3 行になり、各行が独立した JSON オブジェクトで、
        読み戻した結果が追記順序と一致することを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            records = [
                {"record_id": "R00_1", "message": "first record"},
                {"record_id": "R00_2", "message": "second record"},
                {"record_id": "R00_3", "message": "third record"},
            ]

            for record in records:
                collector.append_record(record)

            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            lines = content.strip().splitlines()
            self.assertEqual(len(lines), 3)

            # 各行を JSON に変換して、順序が正しいことを確認
            loaded_records = [json.loads(line) for line in lines]

            for i, (loaded, expected) in enumerate(zip(loaded_records, records)):
                self.assertEqual(loaded["record_id"], expected["record_id"])
                self.assertEqual(loaded["message"], expected["message"])

    def test_07_existing_data_preservation(self):
        """Test 07：既存データの維持

        Record A を保存した後、Record B と Record C を順に追記し、
        最終ファイルが A、B、C の 3 件を含み、既存データが上書きされていないことを確認する。
        Test 06 と異なり、中間の追加を追跡することで「既存データの維持」を明確に検証する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            # Record A を保存
            record_a = {"record_id": "A", "message": "Record A"}
            collector.append_record(record_a)

            with output_path.open(encoding="utf-8") as file:
                content_after_a = file.read()

            # Record B を追記
            record_b = {"record_id": "B", "message": "Record B"}
            collector.append_record(record_b)

            with output_path.open(encoding="utf-8") as file:
                content_after_b = file.read()

            # Record C を追記
            record_c = {"record_id": "C", "message": "Record C"}
            collector.append_record(record_c)

            with output_path.open(encoding="utf-8") as file:
                final_content = file.read()

            # 最終ファイルに A、B、C の 3 件が存在することを確認
            lines = final_content.strip().splitlines()
            self.assertEqual(len(lines), 3)

            loaded_records = [json.loads(line) for line in lines]

            # A が上書きされていないことを確認
            self.assertEqual(loaded_records[0]["record_id"], "A")
            self.assertEqual(loaded_records[1]["record_id"], "B")
            self.assertEqual(loaded_records[2]["record_id"], "C")

    def test_08_newline_after_each_record(self):
        """Test 08：各 Record 末尾の改行

        追記された Record の末尾に改行文字が存在し、
        OS の差異（LF/CRLF）に関わらず適切であることを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {"record_id": "R00_test", "message": "hello"}
            collector.append_record(record)

            # ファイルの生データをバイナリで読み取り
            with output_path.open("rb") as file:
                raw_content = file.read()

            # 末尾に改行が追加されていること（\n または \r\n）を確認
            self.assertIn(b"\n", raw_content)

            # Content をテキストとして読み取り、JSON が正しいことを確認
            with output_path.open(encoding="utf-8") as file:
                content = file.read()

            lines = content.strip().splitlines()
            self.assertEqual(len(lines), 1)

            loaded_record = json.loads(lines[0])
            self.assertEqual(loaded_record, record)

    def test_12_file_write_failure_with_mock(self):
        """Test 12：ファイル書き込み失敗

        unittest.mock を使ってファイル書き込み処理を制御し、
        例外が呼び出し元に伝播することを確認する。実際の権限変更は行わない。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "record_id": "R00_test",
                "message": "hello with mocked failure",
            }

            # ファイルの open メソッドをモックし、__enter__ で file.write を失敗させる
            import unittest.mock as mock

            # コンテキストマネージャーを Mock する
            mock_file_obj = mock.MagicMock()
            mock_file_obj.write.side_effect = OSError("Simulated write error")
            mock_file_obj.flush.return_value = None
            mock_file_obj.__enter__ = mock.Mock(return_value=mock_file_obj)
            mock_file_obj.__exit__ = mock.Mock(return_value=None)

            with unittest.mock.patch.object(
                Path, "open", return_value=mock_file_obj
            ) as mock_open:
                # write が失敗したため例外が送出されることを確認
                with self.assertRaises(OSError):
                    collector.append_record(record)

            # ファイルは存在しない、または追記されていないことを確認
            self.assertFalse(output_path.exists())

    def test_13_existing_file_intact_on_serialize_failure(self):

    # =========================================================================
    # 異常系
    # =========================================================================

    def test_09_non_dict_input_raises_type_error(self):
        """Test 09：dict 以外の入力

        list、str、int、None をそれぞれ渡した際に TypeError が送出され、
        ファイルが新規作成されない、または既存ファイルの内容が変化しないことを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            # 追記を試みる（ただし実際には成功しないため）
            for input_value in [
                [],                  # list
                "",                  # str
                123,                 # int
                None,                # None
            ]:
                with self.assertRaises(TypeError):
                    collector.append_record(input_value)

            # 例外が発生している間はファイルは存在しない、または変更されていない
            self.assertFalse(output_path.exists())

    def test_10_json_serialize_failure(self):
        """Test 10：JSON シリアライズできない値

        JSON シリアライズ不能な値（object() など）を含む Record を追記し、
        例外が伝播し、不正な JSON 行がファイルに追加されないことを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "invalid": object(),
            }

            # 例外が送出されることを確認
            with self.assertRaises(TypeError):
                collector.append_record(record)

            # ファイルは存在しない、または空である（追記されない）
            if output_path.exists():
                with output_path.open(encoding="utf-8") as file:
                    content = file.read()
                    # 空ファイルか、または追記されていないことを確認
                    self.assertEqual(len(content.strip()), 0)

    def test_11_nan_and_inf_rejected(self):
        """Test 11：NaN/Infinity の拒否

        float("nan") および必要に応じて ±inf を含む Record を追記し、
        allow_nan=False でシリアライズが拒否され、例外が伝播することを検証する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            # NaN のテスト
            record_nan = {
                "value": float("nan"),
            }

            with self.assertRaises(ValueError):
                collector.append_record(record_nan)

            # +Infinity のテスト（ValueError が送出される）
            record_pos_inf = {
                "value": float("inf"),
            }

            with self.assertRaises(ValueError):
                collector.append_record(record_pos_inf)

            # -Infinity のテスト（ValueError が送出される）
            record_neg_inf = {
                "value": float("-inf"),
            }

            with self.assertRaises(ValueError):
                collector.append_record(record_neg_inf)

            # ファイルは存在しない、または追記されていないことを確認
            if output_path.exists():
                with output_path.open(encoding="utf-8") as file:
                    content = file.read()
                    self.assertEqual(len(content.strip()), 0)

    def test_12_file_write_failure_with_mock(self):
        """Test 12：ファイル書き込み失敗

        unittest.mock を使ってファイル書き込み処理を制御し、
        例外が呼び出し元に伝播することを確認する。実際の権限変更は行わない。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            record = {
                "record_id": "R00_test",
                "message": "hello with mocked failure",
            }

            # file.write をモックで制御し、常に例外を発生させる
            import unittest.mock as mock

            with mock.patch.object(type(collector.output_path.open), "__enter__") as mock_context_manager:
                # コンテキストマネージャーを Mock する
                mock_file = mock.MagicMock()
                mock_context_manager.return_value.__enter__.return_value = mock_file
                mock_context_manager.return_value.__exit__.return_value = None

                mock_file.write.side_effect = OSError("Simulated write error")

                # write 失敗時にも flush を呼び出す必要があるため、__exit__ で再試行させる構造にはしない
                # より簡単な方法：write が失敗したら except 処理が必要だが、ここでは単純なモックで検証する
                with self.assertRaises(OSError):
                    collector.append_record(record)

            # ファイルは存在しない、または追記されていないことを確認
            if output_path.exists():
                with output_path.open(encoding="utf-8") as file:
                    content = file.read()
                    self.assertEqual(len(content.strip()), 0)

    def test_13_existing_file_intact_on_serialize_failure(self):
        """Test 13：シリアライズ失敗時に既存ファイルが変更されない

        Record A を保存後、Record B のシリアライズに失敗した場合、
        ファイル内容が完全一致で維持されることを確認する。
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "records.jsonl"

            collector = DataCollector(str(output_path))

            # Record A を保存
            record_a = {
                "record_id": "A",
                "message": "Record A content",
            }
            collector.append_record(record_a)

            # 保存済みファイルの内容を取得
            with output_path.open(encoding="utf-8") as file:
                original_content = file.read()

            # Record B（シリアライズ不可能な値）の追記を試みる
            record_b_invalid = {
                "invalid": object(),
            }

            try:
                collector.append_record(record_b_invalid)
                self.fail("例外が送出されていない")
            except (TypeError, ValueError):
                pass  # 意図的な例外ハンドリング

            # 追記後のファイル内容を確認
            with output_path.open(encoding="utf-8") as file:
                final_content = file.read()

            # 両者が完全に一致することを確認
            self.assertEqual(original_content, final_content)

