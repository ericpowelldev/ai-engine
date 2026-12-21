"""Tests of unwiring: what the wiring's logs list is removed, and every other file stays."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.wired_folder.unwire import unwire_all, unwire_folder
from baseline.wired_folder.writer import Writer

# CORE - UNWIRE TESTS ---------------------------------------------------------------- #


class UnwireTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.wired_root = self.root / "wired"

    def wire(self, files: dict = None, brand: str = "brandx", sub: str = "a") -> Path:
        """Wire the files into a folder of the brand and return that folder."""
        folder = self.wired_root / brand / sub
        writer = Writer(folder, brand=brand, profile=sub)
        for path, content in (files if files is not None else {"one.md": "one\n", "d/two.txt": "two"}).items():
            writer.for_connector("mod", "conn").write(path, content)
        writer.finish()
        return folder

    def test_removes_every_logged_file_and_the_log_and_leaves_the_rest(self) -> None:
        folder = self.wire()
        keep = self.wired_root / "keep.txt"
        keep.write_text("mine")
        other = self.root / "other.txt"
        other.write_text("other")
        logged = {item["path"] for item in json.loads((folder / WIRING_LOG_FILE_NAME).read_text())["files"]}
        self.assertTrue(logged)
        issues = Issues()
        removed = unwire_all(self.wired_root, issues)
        self.assertEqual(len(issues), 0)
        self.assertEqual({Path(p).relative_to(folder.resolve()).as_posix() for p in removed}, logged | {WIRING_LOG_FILE_NAME})
        self.assertFalse(folder.exists())
        self.assertFalse((self.wired_root / "brandx").exists())
        self.assertTrue(keep.exists() and other.exists())


    def test_a_file_that_is_not_logged_stays_and_keeps_its_folder(self) -> None:
        folder = self.wire()
        (folder / "mine.txt").write_text("mine")
        unwire_all(self.wired_root, Issues())
        self.assertEqual([p.name for p in folder.iterdir()], ["mine.txt"])

    def test_every_wiring_log_under_the_root_is_unwired(self) -> None:
        first = self.wire(sub="a")
        second = self.wire(sub="b")
        unwire_all(self.wired_root, Issues())
        self.assertFalse(first.exists() or second.exists())

    def test_a_logged_path_that_leads_outside_is_left_alone(self) -> None:
        folder = self.wire()
        victim = self.root / "victim.txt"
        victim.write_text("keep")
        self.edit_log(folder, ["../../../victim.txt"])
        issues = Issues()
        unwire_all(self.wired_root, issues)
        self.assertTrue(victim.exists())
        self.assertEqual(len(issues), 1)

    def test_an_unreadable_log_is_reported_and_left(self) -> None:
        folder = self.wire()
        (folder / WIRING_LOG_FILE_NAME).write_text("not json")
        issues = Issues()
        unwire_all(self.wired_root, issues)
        self.assertEqual(len(issues), 1)
        self.assertTrue((folder / WIRING_LOG_FILE_NAME).exists())

    def edit_log(self, folder: Path, extra_files: list) -> None:
        """Add the extra files to the wiring log of the folder."""
        log_path = folder / WIRING_LOG_FILE_NAME
        data = json.loads(log_path.read_text())
        data["files"] += [{"path": path, "module": "m", "connector": "c"} for path in extra_files]
        log_path.write_text(json.dumps(data))

    def test_logs_are_searched_only_in_the_brand_and_name_layout(self) -> None:
        deep = self.wire(sub="a/deeper")
        unwire_all(self.wired_root, Issues())
        self.assertTrue((deep / WIRING_LOG_FILE_NAME).exists())

    def test_a_log_that_lists_itself_is_an_issue_and_the_run_goes_on(self) -> None:
        folder = self.wire()
        self.edit_log(folder, [WIRING_LOG_FILE_NAME])
        issues = Issues()
        removed = unwire_all(self.wired_root, issues)
        self.assertEqual(len(issues), 1)
        self.assertFalse(folder.exists())
        self.assertTrue(removed)

    def test_a_logged_path_with_a_nul_byte_is_an_issue_and_the_run_goes_on(self) -> None:
        folder = self.wire()
        self.edit_log(folder, ["bad\0name"])
        issues = Issues()
        unwire_all(self.wired_root, issues)
        self.assertEqual(len(issues), 1)
        self.assertFalse(folder.exists())

    def test_a_file_that_cannot_be_removed_is_an_issue_and_the_run_goes_on(self) -> None:
        folder = self.wire()
        with mock.patch.object(Path, "unlink", side_effect=PermissionError("denied")):
            issues = Issues()
            unwire_all(self.wired_root, issues)
        self.assertGreaterEqual(len(issues), 2)
        self.assertTrue((folder / WIRING_LOG_FILE_NAME).exists())

    def test_a_log_that_is_already_gone_counts_as_done(self) -> None:
        folder = self.wire()
        log_path = folder / WIRING_LOG_FILE_NAME
        real = Path.unlink

        def unlink_after_it_vanished(path, missing_ok=False):
            """Remove a path as the real removal does, after the log file has vanished."""
            if path.name == WIRING_LOG_FILE_NAME:
                real(path)
            real(path, missing_ok=missing_ok)

        with mock.patch.object(Path, "unlink", unlink_after_it_vanished):
            issues = Issues()
            unwire_all(self.wired_root, issues)
        self.assertEqual(len(issues), 0)
        self.assertFalse(log_path.exists())

    def test_a_logged_link_is_removed_and_its_target_stays(self) -> None:
        folder = self.wire()
        victim = self.root / "victim.txt"
        victim.write_text("keep")
        (folder / "link.txt").symlink_to(victim)
        self.edit_log(folder, ["link.txt"])
        unwire_all(self.wired_root, Issues())
        self.assertEqual(victim.read_text(), "keep")
        self.assertFalse((folder / "link.txt").is_symlink())

    def test_a_dry_run_of_one_folder_lists_the_removals_and_removes_nothing(self) -> None:
        folder = self.wire()
        removed = []
        unwire_folder(folder / WIRING_LOG_FILE_NAME, self.wired_root, Issues(), removed, dry_run=True)
        self.assertIn(str(folder.resolve() / WIRING_LOG_FILE_NAME), removed)
        self.assertTrue((folder / WIRING_LOG_FILE_NAME).exists() and (folder / "one.md").exists())

    def test_an_empty_root_is_fine(self) -> None:
        self.assertEqual(unwire_all(self.wired_root, Issues()), [])


if __name__ == "__main__":
    unittest.main()
