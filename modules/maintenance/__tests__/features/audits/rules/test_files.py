"""Tests of the files of an audit: how they are listed and read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

files = import_module_file(RULES_FOLDER / "files.py")

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FILES = (
    "README.md",
    "module.json",
    "notes.txt",
    "utils/tool.py",
    "utils/__tests__/test_tool.py",
    "utils/__fixtures__/planted.md",
    "utils/__pycache__/tool.md",
    ".hidden/secret.md",
    "wiring/start.sh",
)

# CORE - FILES TESTS ---------------------------------------------------------------- #


class FilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name)
        for relative in MODULE_FILES:
            path = cls.folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"text of {relative}\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def relative(self, paths) -> list:
        """Give paths relative to the module's folder."""
        return [path.relative_to(self.folder).as_posix() for path in paths]

    def test_the_audited_files_leave_out_caches_fixtures_hidden_folders_and_other_suffixes(self) -> None:
        listed = self.relative(files.list_audited_files(self.folder))
        self.assertEqual(listed, ["README.md", "module.json", "utils/tool.py", "utils/__tests__/test_tool.py", "wiring/start.sh"])

    def test_tests_are_left_out_when_asked(self) -> None:
        self.assertNotIn("utils/__tests__/test_tool.py", self.relative(files.list_audited_files(self.folder, skip_tests=True)))
        self.assertEqual(self.relative(files.list_audited_files(self.folder, suffixes=(".txt",))), ["notes.txt"])
        self.assertIn("notes.txt", self.relative(files.list_audited_files(self.folder, suffixes=None)))

    def test_a_folder_left_out_is_never_entered_by_either_listing(self) -> None:
        left_out = [self.folder / "utils"]
        self.assertEqual(self.relative(files.list_audited_files(self.folder, left_out=left_out)), ["README.md", "module.json", "wiring/start.sh"])
        self.assertEqual(self.relative(files.list_text_files(self.folder, left_out=left_out)), ["README.md", "module.json", "notes.txt", "wiring/start.sh"])

    def test_the_files_that_an_audit_keeps_apart_are_listed_only_when_asked(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "audit").mkdir()
            others = {Path("audit", "items.json"), Path("planted.json")}
            for path in (*files.SET_APART_FILES, *others):
                (folder / path).write_text("[]", encoding="utf-8")
            for listing in (files.list_text_files, files.list_audited_files):
                self.assertEqual({path.relative_to(folder) for path in listing(folder)}, others)
                self.assertEqual({path.relative_to(folder) for path in listing(folder, with_set_apart=True)}, others | set(files.SET_APART_FILES))

    def test_the_text_listing_enters_tests_and_fixtures_only_when_asked(self) -> None:
        default = self.relative(files.list_text_files(self.folder))
        self.assertIn("utils/__tests__/test_tool.py", default)
        self.assertNotIn("utils/__fixtures__/planted.md", default)
        self.assertIn("utils/__fixtures__/planted.md", self.relative(files.list_text_files(self.folder, with_fixtures=True)))
        self.assertNotIn("utils/__tests__/test_tool.py", self.relative(files.list_text_files(self.folder, with_tests=False)))
        self.assertNotIn("utils/__pycache__/tool.md", self.relative(files.list_text_files(self.folder, with_fixtures=True)))

    def test_files_are_read_by_their_relative_path_and_a_missing_one_has_no_lines(self) -> None:
        read = files.read_audited_files(self.folder, [self.folder / "README.md"])
        self.assertEqual(read, [("README.md", "text of README.md\n")])
        self.assertEqual(files.read_lines(self.folder / "README.md"), ["text of README.md"])
        self.assertEqual(files.read_lines(self.folder / "missing.md"), [])


if __name__ == "__main__":
    unittest.main()
