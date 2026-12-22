"""Tests of the atlas's map of records: the local path of a type and the problems of an entry, on folders of a temporary atlas."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CODE_FOLDER = MODULE_FOLDER / "features" / "atlas"

atlas_map = import_module_file(CODE_FOLDER / "atlas_map.py")
entry_problems = atlas_map.entry_problems
local_path_of = atlas_map.local_path_of
records_of = atlas_map.records_of

# CORE - TESTS ---------------------------------------------------------------- #


class AtlasMapTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.atlas = Path(temporary.name).resolve() / "shop"
        self.atlas.mkdir()

    def test_a_local_path_that_leaves_the_atlas_has_no_place_and_is_a_problem(self) -> None:
        records = {"notes": {"store": "local", "path": "../elsewhere"}, "log": {"store": "local", "path": "notes/log.md"}}
        self.assertIsNone(local_path_of(self.atlas, records, "notes"))
        self.assertEqual(local_path_of(self.atlas, records, "log"), self.atlas / "notes" / "log.md")
        self.assertEqual(entry_problems(self.atlas, records), ["the type notes is local, and its path is missing or leaves the atlas"])

    def test_an_entry_that_is_no_object_is_left_out_and_an_unknown_store_is_a_problem(self) -> None:
        records = records_of({"assets": "assets", "drafts": {"store": "cloud"}})
        self.assertEqual(list(records), ["drafts"])
        self.assertEqual(len(entry_problems(self.atlas, records)), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
