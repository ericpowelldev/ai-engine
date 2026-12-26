"""Tests of the paths and links that Windows writes in ways of its own: a drive, a case that it does not read, a drive as Git Bash names it, and a junction."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from lib.__tests__.links import make_link
from lib.names.system_paths import is_link, native_path, one_spelling, same_path

# CORE - TESTS ---------------------------------------------------------------- #


@unittest.skipUnless(os.name == "nt", "only Windows has drives")
class WindowsPathsTest(unittest.TestCase):
    def test_a_folder_of_the_root_with_one_letter_is_a_drive(self) -> None:
        self.assertEqual([native_path(path) for path in ("/q/work/a", "/q", "/work/a", "Q:/a")], ["Q:/work/a", "Q:/", "/work/a", "Q:/a"])

    def test_every_way_to_write_a_path_is_one(self) -> None:
        self.assertTrue(same_path("q:\\Work", "Q:\\work"))
        self.assertEqual({one_spelling(path) for path in ("q:\\work\\a.md", "Q:/work/a.md", "/q/work/a.md")}, {"Q:/work/a.md"})


@unittest.skipIf(os.name == "nt", "every system but Windows")
class PosixPathsTest(unittest.TestCase):
    def test_a_path_stays_as_it_is(self) -> None:
        for path in ("/q/work/a", "C:a", "a\\b"):
            with self.subTest(path=path):
                self.assertEqual((native_path(path), one_spelling(path)), (path, path))
        self.assertFalse(same_path("/Work", "/work"))


class IsLinkTest(unittest.TestCase):
    def test_only_a_link_is_one(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            shelf, link = Path(name) / "shelf", Path(name) / "link"
            shelf.mkdir()
            make_link(shelf, link)
            self.assertEqual([is_link(path) for path in (link, shelf, Path(name) / "none")], [True, False, False])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
