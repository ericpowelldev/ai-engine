"""Tests of the audit `places_of_tests`: where tests and fixtures sit, what they mirror, and the `__init__.py` files that tests folders never hold."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

files = import_module_file(RULES_FOLDER / "files.py")
places_of_tests = import_module_file(RULES_FOLDER / "places_of_tests.py")

# CONSTANTS ---------------------------------------------------------------- #

# The name that marks a module's folder, made up for the tests.
MARK = "part.json"

# HELPERS ---------------------------------------------------------------- #


def make(root: Path, *folders: str, files: tuple = ()) -> None:
    """Make folders and empty files under a root."""
    for relative in folders:
        (root / relative).mkdir(parents=True, exist_ok=True)
    for relative in files:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text("", encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class PlacesOfTestsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def found(self, code_parts: tuple = (), left_out: tuple = ()) -> List[str]:
        """Give the place of each finding on the folder."""
        return [finding.path for finding in places_of_tests.places_of_tests_findings(self.folder, MARK, code_parts, left_out)]

    def engine(self) -> None:
        """Make an engine in the shape: the root's two folders, two parts of code, and an example module."""
        make(
            self.folder,
            files.TESTS_FOLDER,
            f"{files.FIXTURES_FOLDER}/sessions",
            f"core/{files.TESTS_FOLDER}/topic",
            "core/topic",
            f"helpers/{files.TESTS_FOLDER}",
            f"examples/one/{files.TESTS_FOLDER}/topic",
            "examples/one/topic",
            files=(f"examples/one/{MARK}",),
        )

    def test_an_engine_and_a_module_in_the_shape_give_nothing(self) -> None:
        self.engine()
        self.assertEqual(self.found(("core", "helpers")), [])
        self.assertEqual([f.path for f in places_of_tests.places_of_tests_findings(self.folder / "examples/one", MARK)], [])

    def test_a_folder_below_the_top_is_found_and_nothing_is_read_inside_fixtures(self) -> None:
        make(self.folder, f"{files.TESTS_FOLDER}/topic/{files.TESTS_FOLDER}", f"topic/{files.FIXTURES_FOLDER}", f"{files.FIXTURES_FOLDER}/planted/{files.TESTS_FOLDER}", f"{files.TESTS_FOLDER}/missing")
        self.assertEqual(
            self.found(),
            [f"{files.FIXTURES_FOLDER}/planted", f"{files.TESTS_FOLDER}/missing", f"{files.TESTS_FOLDER}/topic/{files.TESTS_FOLDER}", f"topic/{files.FIXTURES_FOLDER}"],
        )

    def test_hidden_folders_caches_and_the_folders_left_out_are_not_read(self) -> None:
        make(self.folder, f".hidden/deep/{files.TESTS_FOLDER}", f"{files.CACHE_FOLDER}/{files.TESTS_FOLDER}", f"{files.TESTS_FOLDER}/{files.CACHE_FOLDER}", f"others/x/deep/{files.TESTS_FOLDER}")
        self.assertEqual(self.found(left_out=(self.folder / "others",)), [])

    def test_the_engines_root_has_its_two_folders_and_each_code_part_its_tests(self) -> None:
        make(self.folder, "core", "helpers")
        self.assertEqual(self.found(("core", "helpers")), [files.FIXTURES_FOLDER, files.TESTS_FOLDER, f"core/{files.TESTS_FOLDER}", f"helpers/{files.TESTS_FOLDER}"])

    def test_in_the_engine_the_roots_tests_mirror_nothing_and_each_part_mirrors_and_no_other_folder_holds_tests(self) -> None:
        self.engine()
        make(
            self.folder,
            f"{files.TESTS_FOLDER}/anything",
            f"{files.TESTS_FOLDER}/anything/{files.FIXTURES_FOLDER}",
            f"core/{files.TESTS_FOLDER}/gone",
            f"examples/one/{files.FIXTURES_FOLDER}/gone",
            f"docs/{files.TESTS_FOLDER}",
        )
        self.assertEqual(
            self.found(("core", "helpers")),
            [f"{files.TESTS_FOLDER}/anything/{files.FIXTURES_FOLDER}", f"core/{files.TESTS_FOLDER}/gone", f"docs/{files.TESTS_FOLDER}", f"examples/one/{files.FIXTURES_FOLDER}/gone"],
        )

    def test_an_init_file_in_a_tests_folder_is_found_at_any_depth_and_not_in_fixtures(self) -> None:
        make(
            self.folder,
            "deep",
            files=(
                f"{files.TESTS_FOLDER}/__init__.py",
                f"{files.TESTS_FOLDER}/deep/__init__.py",
                f"{files.FIXTURES_FOLDER}/{files.TESTS_FOLDER}/__init__.py",
                f"{files.FIXTURES_FOLDER}/deep/{files.TESTS_FOLDER}/__init__.py",
                "deep/__init__.py",
            ),
        )
        self.assertEqual(self.found(), [f"{files.TESTS_FOLDER}/__init__.py", f"{files.TESTS_FOLDER}/deep/__init__.py"])


if __name__ == "__main__":
    unittest.main()
