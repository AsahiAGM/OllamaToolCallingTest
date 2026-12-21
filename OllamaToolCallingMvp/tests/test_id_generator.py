import unittest
import re
from uuid import UUID


class TestIdGenerator(unittest.TestCase):
    """テストスイート：IdGenerator クラスの機能を検証します。"""

    def setUp(self) -> None:
        """各テストの前段で IdGenerator インスタンスを作成します。"""
        from learning_data.collection.id_generator import IdGenerator
        self.generator = IdGenerator()

    # ============================
    # Session ID テスト
    # ============================

    def test_generate_session_id_returns_string(self):
        """generate_session_id() が文字列を返すことを確認します。"""
        result = self.generator.generate_session_id()
        self.assertIsInstance(result, str)

    def test_generate_session_id_is_valid_uuid_format(self):
        """Session ID の UUID 形式が正しいことを確認します。8-4-4-4-12 のハイフン区切り形式。"""
        result = self.generator.generate_session_id()
        # 8-4-4-4-12 フォーマットで小文字の 16 進数を確認
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        self.assertIsNotNone(re.match(pattern, result))

    def test_generate_session_id_version_is_7(self):
        """UUID Version が 7 であることを確認します。"""
        result = self.generator.generate_session_id()
        # UUID の version nibble は第 3 シークレットの最初の文字（位置 12-15）で表される
        parts = result.split('-')
        # 0-based インデックスでの第 3 パートは「[0-9a-f]{4}」の位置で、version が 1 つ目のバイト
        version_part = parts[2]
        self.assertEqual(int(version_part[0], 16), 7)

    def test_generate_session_id_variant_is_rfc_compatible(self):
        """UUID Variant が RFC 4122 互換であることを確認します。"""
        result = self.generator.generate_session_id()
        parts = result.split('-')
        # Variant nibble は第 4 シークレットの最初の文字（位置 16-19）
        variant_part = parts[3]
        # RFC 4122 compliant variants: 8, 9, a, b
        self.assertIn(variant_part[0], '89ab')

    def test_generate_session_id_unique(self):
        """複数回生成した ID が重複しないことを確認します。"""
        ids = [self.generator.generate_session_id() for _ in range(10)]
        # 10 回の生成で重複がないことを確認
        self.assertEqual(len(set(ids)), 10)

    # ============================
    # Record ID テスト
    # ============================

    def test_generate_record_id_r00(self):
        """R00 の Record ID を生成できることを確認します。"""
        result = self.generator.generate_record_id("R00")
        self.assertEqual(result.startswith("R00_"), True)

    def test_generate_record_id_r01(self):
        """R01 の Record ID を生成できることを確認します。"""
        result = self.generator.generate_record_id("R01")
        self.assertEqual(result.startswith("R01_"), True)

    def test_generate_record_id_r02(self):
        """R02 の Record ID を生成できることを確認します。"""
        result = self.generator.generate_record_id("R02")
        self.assertEqual(result.startswith("R02_"), True)

    def test_generate_record_id_r03(self):
        """R03 の Record ID を生成できることを確認します。"""
        result = self.generator.generate_record_id("R03")
        self.assertEqual(result.startswith("R03_"), True)

    def test_generate_record_id_r04(self):
        """R04 の Record ID を生成できることを確認します。"""
        result = self.generator.generate_record_id("R04")
        self.assertEqual(result.startswith("R04_"), True)

    def test_generate_record_id_format_matches_schema(self):
        """生成結果が既存 Schema の Record ID 形式と一致することを確認します。"""
        pattern = r"^R0[01234]_[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
        result = self.generator.generate_record_id("R00")
        self.assertIsNotNone(re.match(pattern, result))

    def test_generate_record_id_uuid_version_is_7(self):
        """Record ID の UUID 部分の Version が 7 であることを確認します。"""
        result = self.generator.generate_record_id("R01")
        # UUID 部分は _ から分離して確認
        uuid_part = result.split("_")[1]
        parts = uuid_part.split("-")
        # Version は第 3 パートの最初の文字で表される
        version_digit = int(parts[2][0], 16)
        self.assertEqual(version_digit, 7)

    def test_generate_record_id_uuid_variant_is_rfc_compatible(self):
        """Record ID の UUID 部分の Variant が RFC 互換であることを確認します。"""
        result = self.generator.generate_record_id("R02")
        uuid_part = result.split("_")[1]
        parts = uuid_part.split("-")
        # Variant は第 4 パートの最初の文字で表される
        variant_char = parts[3][0]
        self.assertIn(variant_char, "89ab")

    def test_generate_record_id_unique(self):
        """複数回生成した Record ID が重複しないことを確認します。"""
        results = [self.generator.generate_record_id("R01") for _ in range(20)]
        self.assertEqual(len(set(results)), 20)

    # ============================
    # 入力検証テスト
    # ============================

    def test_none_input_raises_typeerror(self):
        """None 入力は TypeError を送出することを確認します。"""
        with self.assertRaises(TypeError):
            self.generator.generate_record_id(None)

    def test_integer_input_raises_typeerror(self):
        """整数入力は TypeError を送出することを確認します。"""
        with self.assertRaises(TypeError):
            self.generator.generate_record_id(123)

    def test_list_input_raises_typeerror(self):
        """リスト入力は TypeError を送出することを確認します。"""
        with self.assertRaises(TypeError):
            self.generator.generate_record_id(["R00"])

    def test_dict_input_raises_typeerror(self):
        """辞書入力は TypeError を送出することを確認します。"""
        with self.assertRaises(TypeError):
            self.generator.generate_record_id({"type": "R00"})

    def test_float_input_raises_typeerror(self):
        """浮動小数点入力は TypeError を送出することを確認します。"""
        with self.assertRaises(TypeError):
            self.generator.generate_record_id(3.14)

    def test_empty_string_input_raises_valueerror(self):
        """空文字列は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("")

    def test_r05_input_raises_valueerror(self):
        """R05 入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R05")

    def test_r06_input_raises_valueerror(self):
        """R06 入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R06")

    def test_lowercase_r00_input_raises_valueerror(self):
        """小文字の r00 入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("r00")

    def test_trailing_space_r00_input_raises_valueerror(self):
        """末尾に空白が含まれる R00 は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R00 ")

    def test_leading_space_r00_input_raises_valueerror(self):
        """先頭に空白が含まれる R00 は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id(" R00")

    def test_middle_space_input_raises_valueerror(self):
        """中央に空白が含まれる入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R 00")

    def test_mixed_case_r0_input_raises_valueerror(self):
        """大小文字を混合した R00 のような入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R00x")

    def test_unknown_string_input_raises_valueerror(self):
        """任意の未知文字列は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("UNKNOWN")

    def test_special_characters_input_raises_valueerror(self):
        """特殊文字を含む入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R00!")

    def test_underscore_in_type_raises_valueerror(self):
        """アンダースコアを含む入力は ValueError を送出することを確認します。"""
        with self.assertRaises(ValueError):
            self.generator.generate_record_id("R_00")


if __name__ == "__main__":
    unittest.main()
