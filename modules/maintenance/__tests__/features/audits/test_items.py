"""Tests of the audit items as the inventory lists them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

AUDITS_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits"

audit_items = import_module_file(AUDITS_FOLDER / "items.py")

# CORE - ITEMS ---------------------------------------------------------------- #


class ItemsTest(unittest.TestCase):
    def test_items_carry_their_id_and_source(self) -> None:
        items = audit_items.inventory_items([{"name": "n", "question": "q?", "evidence": "e"}], "shop")
        self.assertEqual(items, [{"id": audit_items.item_id("shop", "n"), "name": "n", "question": "q?", "evidence": "e", "source": "shop"}])

    def test_only_judged_items_are_listed_with_their_pack_and_principle(self) -> None:
        judged = {"name": "j", "question": "q?", "evidence": "e", "pack": "jars", "principle": "Label the jars"}
        items = audit_items.inventory_items([{"name": "s", "audit": "labels"}, {**judged, "target": "module"}, {"name": "u", "unchecked": "why"}], "shop")
        self.assertEqual(items, [{"id": audit_items.item_id("shop", "j"), **judged, "source": "shop"}])


if __name__ == "__main__":
    unittest.main()
