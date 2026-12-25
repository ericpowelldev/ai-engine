"""Tests of the atlas's creation: the table of places that a map gives."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]

atlas_creation = import_module_file(MODULE_FOLDER / "features" / "atlas" / "atlas_creation.py")

# CORE - TESTS ---------------------------------------------------------------- #


class RenderPlacesTest(unittest.TestCase):
    def test_an_outside_type_stays_one_row_with_its_form_in_the_third_column(self) -> None:
        records = {"recipes": {"store": "outside", "where": "The blue binder | top\nshelf", "form": "One page | per\nrecipe"}}
        rows = atlas_creation.render_places(records).splitlines()
        self.assertEqual(rows[2:], [r"| recipes | The blue binder \| top shelf | One page \| per recipe |"])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
