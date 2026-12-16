import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.file_writer import (
    create_file,
    insert_file_lines,
    delete_file_lines,
    replace_file_lines
)

class TestInsertFileLines(unittest.TestCase):

    def _insert(self, root: Path, initial: bytes, line: int, text: str) -> bytes:
        target = root / "sample.txt"
        target.write_bytes(initial)

        with patch(
            "tools.file_writer.resolve_workspace_file",
            return_value=target
        ):
            insert_file_lines("sample.txt", line, text)

        return target.read_bytes()

    def test_insert_at_file_start(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 1, "new"
            )
        self.assertEqual(result, b"new\nalpha\nbeta\n")

    def test_insert_in_middle(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\ngamma\n", 2, "new"
            )
        self.assertEqual(result, b"alpha\nnew\nbeta\ngamma\n")

    def test_insert_at_file_end(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 3, "new"
            )
        self.assertEqual(result, b"alpha\nbeta\nnew\n")

    def test_insert_multiple_lines(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"alpha\nbeta\n", 2, "one\ntwo"
            )
        self.assertEqual(result, b"alpha\none\ntwo\nbeta\n")

    def test_lf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb\n", 2, "x"
            )
        self.assertNotIn(b"\r\n", result)
        self.assertEqual(result, b"a\nx\nb\n")

    def test_crlf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\r\nb\r\n", 2, "x\ny"
            )
        self.assertEqual(result, b"a\r\nx\r\ny\r\nb\r\n")

    def test_existing_trailing_newline_is_preserved_when_inserting_before_lines(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb\n", 2, "x"
            )
        self.assertTrue(result.endswith(b"\n"))

    def test_no_trailing_newline_is_preserved_when_appending_text_without_newline(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\nb", 3, "x"
            )
        self.assertEqual(result, b"a\nb\nx")
        self.assertFalse(result.endswith(b"\n"))

    def test_insert_into_empty_file(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(Path(temp_dir), b"", 1, "hello")
        self.assertEqual(result, b"hello")

    def test_blank_lines_are_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir), b"a\n\nb\n", 3, "x"
            )
        self.assertEqual(result, b"a\n\nx\nb\n")

    def test_missing_file(self):
        with TemporaryDirectory() as temp_dir:
            with patch(
                "tools.file_writer.resolve_workspace_file",
                side_effect=FileNotFoundError
            ):
                with self.assertRaises(FileNotFoundError):
                    insert_file_lines("missing.txt", 1, "x")

    def test_absolute_path_rejected_by_shared_resolver(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                side_effect=ValueError("Absolute paths are not allowed.")
            ):
                with self.assertRaises(ValueError):
                    insert_file_lines(str(target), 1, "x")

    def test_workspace_escape_rejected_by_shared_resolver(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=ValueError("File path is outside the workspace.")
        ):
            with self.assertRaises(ValueError):
                insert_file_lines("../outside.txt", 1, "x")

    def test_invalid_insert_line(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                for invalid in (0, -1, True, 1.5, "1"):
                    with self.subTest(insert_line=invalid):
                        with self.assertRaises(ValueError):
                            insert_file_lines("sample.txt", invalid, "x")

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 3, "x")

    def test_invalid_insert_text(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_text("a\n", encoding="utf-8")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(TypeError):
                    insert_file_lines("sample.txt", 1, 123)

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 1, "")

                with self.assertRaises(ValueError):
                    insert_file_lines("sample.txt", 1, "bad\x00text")

    def test_insert_into_empty_file_uses_lf(self):
        with TemporaryDirectory() as temp_dir:
            result = self._insert(
                Path(temp_dir),
                b"",
                1,
                "hello\nworld"
            )

        self.assertEqual(result, b"hello\nworld")
        self.assertNotIn(b"\r\n", result)

    
    def test_mixed_newlines_are_normalized_to_majority_lf(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\nb\r\nc\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                result = insert_file_lines(
                    "sample.txt", 2, "new"
                )

            self.assertEqual(
                target.read_bytes(),
                b"a\nnew\nb\nc\n"
            )
            self.assertIn(
                "Automatically normalized mixed newline styles to LF",
                result
            )

    def test_mixed_newlines_are_normalized_to_majority_crlf(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\r\nb\nc\r\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                insert_file_lines("sample.txt", 2, "new")

            self.assertEqual(
                target.read_bytes(),
                b"a\r\nnew\r\nb\r\nc\r\n"
            )

    def test_mixed_newlines_are_normalized_to_majority_cr(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\nc\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                insert_file_lines("sample.txt", 2, "new")

            self.assertEqual(
                target.read_bytes(),
                b"a\rnew\rb\rc\r"
            )

    def test_cr_only_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                insert_file_lines("sample.txt", 2, "new")

            self.assertEqual(
                target.read_bytes(),
                b"a\rnew\rb\r"
            )

    def test_tied_newline_counts_are_rejected_without_modification(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"a\nb\r\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaisesRegex(ValueError, "tied"):
                    insert_file_lines("sample.txt", 1, "new")

            self.assertEqual(target.read_bytes(), original)

class TestDeleteFileLines(unittest.TestCase):

    def _delete(
        self,
        root: Path,
        initial: bytes,
        start_line: int,
        end_line: int
    ) -> bytes:
        target = root / "sample.txt"
        target.write_bytes(initial)

        with patch(
            "tools.file_writer.resolve_workspace_file",
            return_value=target
        ):
            delete_file_lines(
                "sample.txt",
                start_line,
                end_line
            )

        return target.read_bytes()

    def test_delete_first_line(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\n",
                1,
                1
            )
        self.assertEqual(result, b"b\nc\n")

    def test_delete_middle_line(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\n",
                2,
                2
            )
        self.assertEqual(result, b"a\nc\n")

    def test_delete_last_line(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\n",
                3,
                3
            )
        self.assertEqual(result, b"a\nb\n")

    def test_delete_multiple_lines(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\nd\ne\n",
                2,
                4
            )
        self.assertEqual(result, b"a\ne\n")

    def test_lf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\n",
                2,
                2
            )
        self.assertEqual(result, b"a\nc\n")
        self.assertNotIn(b"\r\n", result)

    def test_crlf_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\r\nb\r\nc\r\n",
                2,
                2
            )
        self.assertEqual(result, b"a\r\nc\r\n")

    def test_trailing_newline_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc\n",
                2,
                2
            )
        self.assertTrue(result.endswith(b"\n"))

    def test_missing_trailing_newline_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\nb\nc",
                2,
                2
            )
        self.assertEqual(result, b"a\nc")
        self.assertFalse(result.endswith(b"\n"))

    def test_blank_lines_are_counted(self):
        with TemporaryDirectory() as temp_dir:
            result = self._delete(
                Path(temp_dir),
                b"a\n\nb\n",
                2,
                2
            )
        self.assertEqual(result, b"a\nb\n")

    def test_empty_file_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    delete_file_lines("sample.txt", 1, 1)

            self.assertEqual(target.read_bytes(), b"")

    def test_missing_file(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=FileNotFoundError
        ):
            with self.assertRaises(FileNotFoundError):
                delete_file_lines("missing.txt", 1, 1)

    def test_absolute_path_rejected_by_shared_resolver(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=ValueError("Absolute paths are not allowed.")
        ):
            with self.assertRaises(ValueError):
                delete_file_lines("C:/outside.txt", 1, 1)

    def test_workspace_escape_rejected_by_shared_resolver(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=ValueError("File path is outside the workspace.")
        ):
            with self.assertRaises(ValueError):
                delete_file_lines("../outside.txt", 1, 1)

    def test_invalid_start_line(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                for invalid in (0, -1, True, 1.5, "1"):
                    with self.subTest(start_line=invalid):
                        with self.assertRaises(ValueError):
                            delete_file_lines(
                                "sample.txt",
                                invalid,
                                1
                            )

    def test_invalid_end_line(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                for invalid in (0, -1, True, 1.5, "1"):
                    with self.subTest(end_line=invalid):
                        with self.assertRaises(ValueError):
                            delete_file_lines(
                                "sample.txt",
                                1,
                                invalid
                            )

                with self.assertRaises(ValueError):
                    delete_file_lines("sample.txt", 2, 1)

    def test_end_line_out_of_range(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\nb\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    delete_file_lines("sample.txt", 1, 3)

            self.assertEqual(target.read_bytes(), b"a\nb\n")

    def test_invalid_utf8_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"\xff\xfe")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    delete_file_lines("sample.txt", 1, 1)

            self.assertEqual(target.read_bytes(), b"\xff\xfe")

    # def _assert_mixed_newlines_rejected(self, initial: bytes):
    #     with TemporaryDirectory() as temp_dir:
    #         target = Path(temp_dir) / "sample.txt"
    #         target.write_bytes(initial)

    #         with patch(
    #             "tools.file_writer.resolve_workspace_file",
    #             return_value=target
    #         ):
    #             with self.assertRaisesRegex(
    #                 ValueError,
    #                 "Mixed newline characters detected"
    #             ):
    #                 delete_file_lines("sample.txt", 1, 1)

    #         self.assertEqual(target.read_bytes(), initial)

    
    def test_mixed_newlines_are_normalized_before_deletion(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\nb\r\nc\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                result = delete_file_lines(
                    "sample.txt", 2, 2
                )

            self.assertEqual(target.read_bytes(), b"a\nc\n")
            self.assertIn(
                "Automatically normalized mixed newline styles to LF",
                result
            )

    def test_mixed_newlines_are_normalized_to_majority_cr(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\nc\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                delete_file_lines("sample.txt", 2, 2)

            self.assertEqual(
                target.read_bytes(),
                b"a\rc\r"
            )

    def test_cr_only_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                delete_file_lines("sample.txt", 2, 2)

            self.assertEqual(target.read_bytes(), b"a\r")

    def test_tied_newline_counts_are_rejected_without_modification(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"a\nb\r\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaisesRegex(ValueError, "tied"):
                    delete_file_lines("sample.txt", 1, 1)

            self.assertEqual(target.read_bytes(), original)



class TestReplaceFileLines(unittest.TestCase):

    def _replace(
        self,
        initial: bytes,
        start_line: int,
        end_line: int,
        replace_text: str
    ) -> bytes:
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(initial)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                replace_file_lines(
                    "sample.txt",
                    start_line,
                    end_line,
                    replace_text
                )

            return target.read_bytes()

    def test_replace_single_line(self):
        result = self._replace(
            b"alpha\nbeta\ngamma\n",
            2,
            2,
            "new"
        )
        self.assertEqual(result, b"alpha\nnew\ngamma\n")

    def test_replace_multiple_lines(self):
        result = self._replace(
            b"alpha\nbeta\ngamma\ndelta\n",
            2,
            3,
            "new_beta\nnew_gamma"
        )
        self.assertEqual(
            result,
            b"alpha\nnew_beta\nnew_gamma\ndelta\n"
        )

    def test_replace_first_line(self):
        result = self._replace(
            b"alpha\nbeta\n",
            1,
            1,
            "new"
        )
        self.assertEqual(result, b"new\nbeta\n")

    def test_replace_last_line(self):
        result = self._replace(
            b"alpha\nbeta\n",
            2,
            2,
            "new"
        )
        self.assertEqual(result, b"alpha\nnew\n")

    def test_replace_all_lines(self):
        result = self._replace(
            b"alpha\nbeta\n",
            1,
            2,
            "replacement"
        )
        self.assertEqual(result, b"replacement\n")

    def test_replace_single_line_preserves_trailing_newline(self):
        result = self._replace(
            b"alpha\n",
            1,
            1,
            "replacement"
        )
        self.assertEqual(result, b"replacement\n")

    def test_replace_with_multiple_lines(self):
        result = self._replace(
            b"alpha\nbeta\n",
            1,
            1,
            "one\ntwo\nthree"
        )
        self.assertEqual(
            result,
            b"one\ntwo\nthree\nbeta\n"
        )

    def test_replace_crlf_file(self):
        result = self._replace(
            b"alpha\r\nbeta\r\ngamma\r\n",
            2,
            2,
            "new"
        )
        self.assertEqual(
            result,
            b"alpha\r\nnew\r\ngamma\r\n"
        )

    def test_replace_rejects_empty_text(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"alpha\nbeta\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    replace_file_lines(
                        "sample.txt", 1, 1, ""
                    )

            self.assertEqual(target.read_bytes(), original)

    def test_replace_rejects_invalid_range(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"alpha\nbeta\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    replace_file_lines(
                        "sample.txt", 2, 1, "new"
                    )

                with self.assertRaises(ValueError):
                    replace_file_lines(
                        "sample.txt", 1, 3, "new"
                    )

            self.assertEqual(target.read_bytes(), original)

    def test_replace_rejects_invalid_text(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"alpha\nbeta\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(TypeError):
                    replace_file_lines(
                        "sample.txt", 1, 1, 123
                    )

                with self.assertRaises(ValueError):
                    replace_file_lines(
                        "sample.txt", 1, 1, "bad\x00text"
                    )

            self.assertEqual(target.read_bytes(), original)

    
    def test_replace_does_not_modify_original_when_atomic_write_fails(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"alpha\nbeta\ngamma\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ), patch(
                "tools.file_writer._atomic_write",
                side_effect=OSError("Simulated write failure")
            ):
                with self.assertRaisesRegex(
                    OSError,
                    "Simulated write failure"
                ):
                    replace_file_lines(
                        "sample.txt",
                        2,
                        2,
                        "replacement"
                    )

            self.assertEqual(target.read_bytes(), original)

    def test_replace_rejects_invalid_utf8(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"\xff\xfe"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaises(ValueError):
                    replace_file_lines(
                        "sample.txt",
                        1,
                        1,
                        "replacement"
                    )

            self.assertEqual(target.read_bytes(), original)

    def test_replace_rejects_workspace_escape(self):
        with patch(
            "tools.file_writer.resolve_workspace_file",
            side_effect=ValueError(
                "File path is outside the workspace."
            )
        ):
            with self.assertRaises(ValueError):
                replace_file_lines(
                    "../outside.txt",
                    1,
                    1,
                    "replacement"
                )

    def test_replace_all_crlf_lines_preserves_crlf(self):
        result = self._replace(
            b"alpha\r\nbeta\r\n",
            1,
            2,
            "one\ntwo"
    )

        self.assertEqual(result, b"one\r\ntwo\r\n")

    
    def test_mixed_newlines_are_normalized_before_replacement(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\nb\r\nc\n")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                result = replace_file_lines(
                    "sample.txt", 2, 2, "replacement"
                )

            self.assertEqual(
                target.read_bytes(),
                b"a\nreplacement\nc\n"
            )
            self.assertIn(
                "Automatically normalized mixed newline styles to LF",
                result
            )

    def test_mixed_newlines_are_normalized_to_majority_cr(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\nc\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                replace_file_lines("sample.txt", 2, 2, "replacement")

            self.assertEqual(
                target.read_bytes(),
                b"a\rreplacement\rc\r"
            )

    def test_cr_only_is_preserved(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            target.write_bytes(b"a\rb\r")

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                replace_file_lines("sample.txt", 2, 2, "replacement")

            self.assertEqual(
                target.read_bytes(),
                b"a\rreplacement\r"
            )

    def test_tied_newline_counts_are_rejected_without_modification(self):
        with TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "sample.txt"
            original = b"a\nb\r\n"
            target.write_bytes(original)

            with patch(
                "tools.file_writer.resolve_workspace_file",
                return_value=target
            ):
                with self.assertRaisesRegex(ValueError, "tied"):
                    replace_file_lines(
                        "sample.txt", 1, 1, "replacement"
                    )

            self.assertEqual(target.read_bytes(), original)

    def test_replace_preserves_missing_trailing_newline(self):
        result = self._replace(
            b"alpha\nbeta",
            2,
            2,
            "replacement"
        )

        self.assertEqual(result, b"alpha\nreplacement")
        self.assertFalse(result.endswith(b"\n"))


class TestCreateFile(unittest.TestCase):

    def _create(self, root: Path, file_path: str, content: str) -> Path:
        target = root / file_path
        target.parent.mkdir(parents=True, exist_ok=True)

        with patch(
            "tools.file_writer.get_workspace_root",
            return_value=root
        ):
            create_file(file_path, content)

        return target

    def test_create_file(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = self._create(
                root,
                "temporaryWorkspace/tc_test.py",
                'print("hello world!!")'
            )

            self.assertTrue(target.is_file())
            self.assertEqual(
                target.read_text(encoding="utf-8"),
                'print("hello world!!")'
            )

    def test_existing_file_is_not_overwritten(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "sample.py"
            target.write_text("original", encoding="utf-8")

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(FileExistsError):
                    create_file("sample.py", "replacement")

            self.assertEqual(
                target.read_text(encoding="utf-8"),
                "original"
            )

    def test_absolute_path_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    create_file(str(root / "sample.py"), "content")

    def test_workspace_escape_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    create_file("../outside.py", "content")

    def test_missing_parent_directory_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(FileNotFoundError):
                    create_file("missing/sample.py", "content")

    def test_empty_content_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    create_file("sample.py", "")

    def test_nul_character_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(ValueError):
                    create_file("sample.py", "bad\x00content")

    def test_existing_directory_is_not_modified(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / "sample.py"
            target.mkdir()

            with patch(
                "tools.file_writer.get_workspace_root",
                return_value=root
            ):
                with self.assertRaises(FileExistsError):
                    create_file("sample.py", "content")

            self.assertTrue(target.is_dir())


# end
if __name__ == "__main__":
    unittest.main()
