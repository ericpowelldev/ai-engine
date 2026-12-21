"""Tests of where the engine's tests and fixtures sit: one `__tests__/` and one `__fixtures__/` at the top of the baseline, the library, and each module, the baseline's and the library's mirroring their folders, and the root's two side by side."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.file_names import MODULE_FILE_NAME, MODULES_FOLDER_NAME
from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(__file__).resolve().parents[1]
TEST_FOLDER_NAMES = (FIXTURES_FOLDER, TESTS_FOLDER)

# The parts of the engine that are code, whose tests and fixtures mirror their folders.
CODE_PARTS = ("baseline", "lib")

# HELPERS ---------------------------------------------------------------- #


def parts_with_tests() -> List[Path]:
    """List the baseline, the library, and every module of the engine's `modules/`."""
    modules = sorted(path.parent for path in (ENGINE_ROOT / MODULES_FOLDER_NAME).glob(f"*/{MODULE_FILE_NAME}"))
    return [ENGINE_ROOT / name for name in CODE_PARTS] + modules


def misplaced_test_folders(part: Path) -> List[str]:
    """List each `__tests__/` or `__fixtures__/` folder below the top of a part, relative to the part, looking inside no fixtures folder, cache, or hidden folder."""
    misplaced: List[str] = []
    for current, names, _files in os.walk(part):
        here = Path(current)
        if here != part:
            misplaced.extend((here / name).relative_to(part).as_posix() for name in sorted(names) if name in TEST_FOLDER_NAMES)
        names[:] = [name for name in sorted(names) if name not in (FIXTURES_FOLDER, CACHE_FOLDER) and not name.startswith(".")]
    return misplaced


def unmirrored_folders(part: Path) -> List[str]:
    """List each folder directly in a part's `__tests__/` or `__fixtures__/` that has the name of no folder of the part, relative to the part."""
    return [
        folder.relative_to(part).as_posix()
        for name in TEST_FOLDER_NAMES
        if (part / name).is_dir()
        for folder in sorted((part / name).iterdir())
        if folder.is_dir() and folder.name != CACHE_FOLDER and not (part / folder.name).is_dir()
    ]


# CORE - TESTS ---------------------------------------------------------------- #


class TestLayoutTest(unittest.TestCase):
    def test_no_tests_or_fixtures_folder_sits_below_the_top_of_the_baseline_the_library_or_a_module(self) -> None:
        parts = parts_with_tests()
        self.assertGreater(len(parts), len(CODE_PARTS))
        self.assertEqual([], [f"{part.relative_to(ENGINE_ROOT).as_posix()}/{folder}" for part in parts for folder in misplaced_test_folders(part)])

    def test_the_tests_and_fixtures_of_the_baseline_and_the_library_mirror_their_folders(self) -> None:
        self.assertTrue(all((ENGINE_ROOT / name / TESTS_FOLDER).is_dir() for name in CODE_PARTS))
        self.assertEqual([], [f"{name}/{folder}" for name in CODE_PARTS for folder in unmirrored_folders(ENGINE_ROOT / name)])

    def test_the_root_has_its_tests_and_fixtures_side_by_side_and_no_test_folder_inside_its_tests(self) -> None:
        self.assertTrue((ENGINE_ROOT / TESTS_FOLDER).is_dir())
        self.assertTrue((ENGINE_ROOT / FIXTURES_FOLDER).is_dir())
        self.assertEqual([], [path for path in (ENGINE_ROOT / TESTS_FOLDER).rglob("*") if path.is_dir() and path.name in TEST_FOLDER_NAMES])

    def test_the_layout_checks_find_a_misplaced_or_unmirrored_folder_and_look_inside_no_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            part = Path(folder)
            for relative in (f"{TESTS_FOLDER}/topic/{TESTS_FOLDER}", f"topic/{FIXTURES_FOLDER}", f"{FIXTURES_FOLDER}/planted/{TESTS_FOLDER}", f"{TESTS_FOLDER}/missing"):
                (part / relative).mkdir(parents=True)
            self.assertEqual(misplaced_test_folders(part), [f"{TESTS_FOLDER}/topic/{TESTS_FOLDER}", f"topic/{FIXTURES_FOLDER}"])
            self.assertEqual(unmirrored_folders(part), [f"{FIXTURES_FOLDER}/planted", f"{TESTS_FOLDER}/missing"])


if __name__ == "__main__":
    unittest.main()
