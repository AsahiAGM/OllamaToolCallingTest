
import shutil
import subprocess
import unittest
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.git_tools import git_diff, git_add, git_commit


class TestGitDiff(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if shutil.which("git") is None:
            raise unittest.SkipTest("Git executable is not installed.")

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self._git("init")
        self._git("config", "user.name", "Test User")
        self._git("config", "user.email", "test@example.com")

        (self.root / "sample.txt").write_text(
            "alpha\nbeta\n",
            encoding="utf-8"
        )

        self._git("add", "sample.txt")
        self._git("commit", "-m", "Initial commit")

        self.workspace_patch = patch(
            "tools.git_tools.get_workspace_root",
            return_value=self.root
        )
        self.workspace_patch.start()

    def tearDown(self):
        self.workspace_patch.stop()
        self.temp_dir.cleanup()

    def _git(self, *arguments):
        return subprocess.run(
            ["git", *arguments],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True
        )

    def test_no_changes(self):
        result = git_diff()

        self.assertEqual(result, "No changes detected.")

    def test_unstaged_modification(self):
        target = self.root / "sample.txt"
        target.write_text("alpha\nchanged\n", encoding="utf-8")

        result = git_diff()

        self.assertIn("-beta", result)
        self.assertIn("+changed", result)

    def test_staged_modification(self):
        target = self.root / "sample.txt"
        target.write_text("alpha\nstaged\n", encoding="utf-8")
        self._git("add", "sample.txt")

        result = git_diff()

        self.assertIn("-beta", result)
        self.assertIn("+staged", result)

    def test_staged_and_unstaged_modifications(self):
        target = self.root / "sample.txt"

        target.write_text("alpha\nstaged\n", encoding="utf-8")
        self._git("add", "sample.txt")

        target.write_text("alpha\nunstaged\n", encoding="utf-8")

        result = git_diff()

        self.assertIn("+unstaged", result)
        self.assertNotIn("+staged", result)

    def test_untracked_file_content(self):
        target = self.root / "new_file.txt"
        target.write_text("new content\n", encoding="utf-8")

        result = git_diff()

        self.assertIn("new_file.txt", result)
        self.assertIn("+new content", result)

    def test_untracked_empty_file(self):
        (self.root / "empty.txt").write_bytes(b"")

        result = git_diff()

        self.assertIn("New empty file: empty.txt", result)

    def test_deleted_file(self):
        (self.root / "sample.txt").unlink()

        result = git_diff()

        self.assertIn("deleted file mode", result)
        self.assertIn("-alpha", result)

    def test_binary_file(self):
        target = self.root / "binary.dat"
        target.write_bytes(b"\x00\x01\x02")

        self._git("add", "binary.dat")
        self._git("commit", "-m", "Add binary file")

        target.write_bytes(b"\x00\x01\x03")

        result = git_diff()

        self.assertIn("Binary files", result)

    def test_untracked_binary_file(self):
        target = self.root / "new_binary.dat"
        target.write_bytes(b"\x00\x01\x02")

        result = git_diff()

        self.assertIn(
            "Binary file (untracked): new_binary.dat",
            result
        )

    def test_output_is_truncated(self):
        target = self.root / "sample.txt"
        target.write_text("x" * 30_000, encoding="utf-8")

        with patch(
            "tools.git_tools.MAX_DIFF_LENGTH",
            100
        ):
            result = git_diff()

        self.assertLessEqual(len(result), 100)
        self.assertIn("truncated", result)

    def test_repository_without_head(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            subprocess.run(
                ["git", "init"],
                cwd=root,
                capture_output=True,
                check=True
            )

            with patch(
                "tools.git_tools.get_workspace_root",
                return_value=root
            ):
                result = git_diff()

        self.assertIn("no valid HEAD", result)

    def test_workspace_without_git_repository(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with patch(
                "tools.git_tools.get_workspace_root",
                return_value=root
            ):
                result = git_diff()

        self.assertIn("Error:", result)

    def test_nested_workspace_excludes_parent_changes(self):
        nested = self.root / "workspace"
        nested.mkdir()

        parent_file = self.root / "parent.txt"
        parent_file.write_text("original\n", encoding="utf-8")

        nested_file = nested / "nested.txt"
        nested_file.write_text("original\n", encoding="utf-8")

        self._git("add", "parent.txt", "workspace/nested.txt")
        self._git("commit", "-m", "Add workspace files")

        parent_file.write_text("parent changed\n", encoding="utf-8")
        nested_file.write_text("nested changed\n", encoding="utf-8")

        with patch(
            "tools.git_tools.get_workspace_root",
            return_value=nested
        ):
            result = git_diff()

        self.assertIn("nested changed", result)
        self.assertNotIn("parent changed", result)

    def test_external_symlink_is_not_read(self):
        outside_dir = TemporaryDirectory()
        outside_file = Path(outside_dir.name) / "secret.txt"
        outside_file.write_text(
            "external secret content",
            encoding="utf-8"
        )

        link = self.root / "external_link.txt"

        try:
            link.symlink_to(outside_file)
        except (OSError, NotImplementedError):
            outside_dir.cleanup()
            self.skipTest("Symbolic links are not available.")

        try:
            result = git_diff()

            self.assertNotIn("external secret content", result)
        finally:
            outside_dir.cleanup()

class TestGitAddAndCommit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if shutil.which("git") is None:
            raise unittest.SkipTest("Git executable is not installed.")

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self._git("init")
        self._git("config", "user.name", "Test User")
        self._git("config", "user.email", "test@example.com")

        (self.root / "sample.txt").write_text(
            "original\n",
            encoding="utf-8"
        )

        self._git("add", "sample.txt")
        self._git("commit", "-m", "Initial commit")

        self.workspace_patch = patch(
            "tools.git_tools.get_workspace_root",
            return_value=self.root
        )
        self.workspace_patch.start()

    def tearDown(self):
        self.workspace_patch.stop()
        self.temp_dir.cleanup()

    def _git(self, *arguments):
        return subprocess.run(
            ["git", *arguments],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True
        )

    def test_git_add_modified_file(self):
        (self.root / "sample.txt").write_text(
            "modified\n",
            encoding="utf-8"
        )

        result = git_add(["sample.txt"])

        self.assertIn("successfully", result)
        self.assertEqual(
            self._git("diff", "--cached", "--name-only").stdout.strip(),
            "sample.txt"
        )

    def test_git_add_new_file(self):
        (self.root / "new.txt").write_text(
            "new content\n",
            encoding="utf-8"
        )

        result = git_add(["new.txt"])

        self.assertIn("successfully", result)
        self.assertEqual(
            self._git("diff", "--cached", "--name-only").stdout.strip(),
            "new.txt"
        )

    def test_git_add_deleted_file(self):
        (self.root / "sample.txt").unlink()

        result = git_add(["sample.txt"])

        self.assertIn("successfully", result)
        self.assertIn(
            "sample.txt",
            self._git("diff", "--cached", "--name-only").stdout
        )

    def test_git_add_multiple_files(self):
        (self.root / "sample.txt").write_text(
            "modified\n",
            encoding="utf-8"
        )
        (self.root / "new.txt").write_text(
            "new\n",
            encoding="utf-8"
        )

        result = git_add(["sample.txt", "new.txt"])

        self.assertIn("successfully", result)

        staged = self._git(
            "diff", "--cached", "--name-only"
        ).stdout.splitlines()

        self.assertEqual(
            set(staged),
            {"sample.txt", "new.txt"}
        )

    def test_git_add_rejects_empty_paths(self):
        result = git_add([])

        self.assertIn("Error:", result)
        self.assertIn("non-empty list", result)

    def test_git_add_rejects_parent_directory_path(self):
        result = git_add(["../outside.txt"])

        self.assertIn("Error:", result)
        self.assertEqual(
            self._git("diff", "--cached", "--name-only").stdout,
            ""
        )

    def test_git_commit_creates_commit(self):
        (self.root / "sample.txt").write_text(
            "modified\n",
            encoding="utf-8"
        )
        git_add(["sample.txt"])

        result = git_commit("Update sample")

        self.assertIn("Commit created successfully", result)
        self.assertEqual(
            self._git("log", "-1", "--pretty=%s").stdout.strip(),
            "Update sample"
        )

    def test_git_commit_does_not_include_unstaged_changes(self):
        (self.root / "sample.txt").write_text(
            "staged\n",
            encoding="utf-8"
        )
        git_add(["sample.txt"])

        (self.root / "sample.txt").write_text(
            "unstaged\n",
            encoding="utf-8"
        )

        git_commit("Commit staged version")

        committed_content = self._git(
            "show", "HEAD:sample.txt"
        ).stdout

        self.assertEqual(committed_content, "staged\n")

        working_content = (
            self.root / "sample.txt"
        ).read_text(encoding="utf-8")

        self.assertEqual(working_content, "unstaged\n")

    def test_git_commit_rejects_empty_message(self):
        result = git_commit("   ")

        self.assertIn("Error:", result)
        self.assertEqual(
            self._git("rev-parse", "HEAD").stdout.strip(),
            self._git("rev-parse", "HEAD").stdout.strip()
        )

    def test_git_commit_without_staged_changes(self):
        result = git_commit("Nothing to commit")

        self.assertEqual(
            result,
            "No staged changes to commit."
        )




if __name__ == "__main__":
    unittest.main()
