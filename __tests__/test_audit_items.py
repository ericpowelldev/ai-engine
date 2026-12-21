"""The audit items: every module's `audit/items.json` is in the form of the items of an audit, and its items run through the neutral audit run of the library, from the inventory of the module's files to the gate."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.file_names import MODULES_FOLDER_NAME
from lib.audits.gate import LEDGER_SUFFIX, NOT_IN_AREA, check_gate
from lib.audits.inventory import build_inventory, inventory_items, list_audited_files, read_audited_files
from lib.audits.run_folder import make_run_folder
from lib.forms.audit_items import AUDIT_ITEMS_FILE, read_audit_items

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(__file__).resolve().parents[1]
MODULES_FOLDER = ENGINE_ROOT / MODULES_FOLDER_NAME

# The size of an area in this test: any size above zero runs the same way.
AREA_CHARS = 20000

# HELPERS ---------------------------------------------------------------- #


def modules_with_items() -> List[Path]:
    """List the folders of the modules that have an audit items file, in name order."""
    return sorted(path.parent.parent for path in MODULES_FOLDER.glob(f"*/{AUDIT_ITEMS_FILE.as_posix()}"))


def module_inventory(module: Path) -> dict:
    """Build the inventory of a module: its audited files split into areas, each with the module's items."""
    items, _problems = read_audit_items(module)
    files = read_audited_files(module, list_audited_files(module))
    return build_inventory(module, module.name, files, inventory_items(items, module.name), AREA_CHARS)


def full_ledger(area: dict) -> dict:
    """Write the ledger of a reader who read every line of an area and found each item outside it."""
    return {
        "files_read": [{"path": segment["path"], "first_line": 1, "last_line": max(1, segment["last_line"])} for segment in area["files"]],
        "answers": [{"item": item["id"], "status": NOT_IN_AREA, "reason": "The area holds no part that the item judges."} for item in area["items"]],
        "findings": [],
    }


def write_ledgers(folder: Path, inventory: dict) -> None:
    """Write a full ledger for each area of an inventory into a ledger folder."""
    for area in inventory["areas"]:
        (folder / f"{area['id']}{LEDGER_SUFFIX}").write_text(json.dumps(full_ledger(area)), encoding="utf-8")


# CORE - AUDIT ITEMS TESTS ---------------------------------------------------------------- #


class AuditItemsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.modules = modules_with_items()

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)

    def test_some_module_has_audit_items(self) -> None:
        self.assertTrue(self.modules)

    def test_every_items_file_holds_items_in_the_form_and_no_other(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                items, problems = read_audit_items(module)
                self.assertEqual([], problems)
                self.assertTrue(items)

    def test_the_item_names_of_each_module_are_distinct(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                names = [item["name"] for item in read_audit_items(module)[0]]
                self.assertEqual(len(names), len(set(names)))

    def test_every_module_passes_the_gate_when_each_item_is_answered_in_every_area(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                inventory = module_inventory(module)
                ledgers = make_run_folder(self.base)
                write_ledgers(ledgers, inventory)
                result, problem = check_gate(inventory, ledgers)
                self.assertIsNone(problem)
                self.assertEqual([], result.refusals)
                self.assertEqual(len(read_audit_items(module)[0]) * len(inventory["areas"]), result.answers)

    def test_the_gate_refuses_an_item_of_a_module_left_unanswered(self) -> None:
        inventory = module_inventory(self.modules[0])
        ledgers = make_run_folder(self.base)
        write_ledgers(ledgers, inventory)
        area = inventory["areas"][0]
        ledger = full_ledger(area)
        skipped = ledger["answers"].pop()["item"]
        (ledgers / f"{area['id']}{LEDGER_SUFFIX}").write_text(json.dumps(ledger), encoding="utf-8")
        result, _problem = check_gate(inventory, ledgers)
        self.assertEqual(1, len(result.refusals))
        self.assertIn(skipped, result.refusals[0])


if __name__ == "__main__":
    unittest.main()
