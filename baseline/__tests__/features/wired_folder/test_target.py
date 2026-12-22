"""Tests of the resolving of a path of a wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.features.wired_folder.target import OutsideWiredFolderError, resolve_target

# CORE - TARGET TESTS ---------------------------------------------------------------- #


class ResolveTargetTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name).resolve() / "wired"
        self.root.mkdir()

    def test_a_path_inside_resolves_under_the_root(self) -> None:
        self.assertEqual(resolve_target(self.root, "a/b.txt"), self.root / "a" / "b.txt")

    def test_a_path_that_leads_outside_or_names_no_file_is_refused(self) -> None:
        for path in ("../x", "a/../../x", "..", ".", "", "a/..", WIRING_LOG_FILE_NAME):
            with self.assertRaises(OutsideWiredFolderError, msg=path):
                resolve_target(self.root, path)

    def test_a_nul_byte_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            resolve_target(self.root, "a\0b")

    def test_the_last_name_is_not_followed_but_a_parent_link_is(self) -> None:
        outside = self.root.parent / "outside"
        outside.mkdir()
        (self.root / "last").symlink_to(outside / "file")
        self.assertEqual(resolve_target(self.root, "last"), self.root / "last")
        (self.root / "dir").symlink_to(outside)
        with self.assertRaises(OutsideWiredFolderError):
            resolve_target(self.root, "dir/file")


if __name__ == "__main__":
    unittest.main()
