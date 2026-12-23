"""Tests of the writing of an inventory."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

AUDITS_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits"

reading_inventory = import_module_file(AUDITS_FOLDER / "reading_inventory.py")

# CORE - INVENTORY ---------------------------------------------------------------- #


class WriteInventoryTest(unittest.TestCase):
    def test_an_inventory_is_written_to_the_file_given(self) -> None:
        inventory = {"packs": [{"id": "jars-1", "items": []}]}
        with tempfile.TemporaryDirectory() as out_folder:
            out = Path(out_folder) / "inventory.json"
            reading_inventory.write_inventory(inventory, out)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8")), inventory)


if __name__ == "__main__":
    unittest.main()
