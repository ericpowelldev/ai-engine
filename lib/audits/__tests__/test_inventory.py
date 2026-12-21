"""Tests of the inventory of an audit: the files listed, the items, and the areas built."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from lib.audits.inventory import build_inventory, folder_inventory, inventory_items, item_id, list_audited_files, read_audited_files, read_lines, write_inventory
from lib.forms.audit_items import build_audit_item

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FILES = (
    "README.md",
    "module.json",
    "notes.txt",
    "utils/tool.py",
    "utils/__tests__/test_tool.py",
    "utils/__fixtures__/planted.md",
    "utils/__pycache__/tool.md",
    ".hidden/secret.md",
    "wiring/run.sh",
)

# CORE - INVENTORY TESTS ---------------------------------------------------------------- #


class InventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name)
        for relative in MODULE_FILES:
            path = cls.folder / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"text of {relative}\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def relative(self, paths) -> list:
        """Give paths relative to the module's folder."""
        return [path.relative_to(self.folder).as_posix() for path in paths]

    def test_the_audited_files_leave_out_caches_fixtures_hidden_folders_and_other_suffixes(self) -> None:
        listed = self.relative(list_audited_files(self.folder))
        self.assertEqual(listed, ["README.md", "module.json", "utils/tool.py", "utils/__tests__/test_tool.py", "wiring/run.sh"])

    def test_tests_are_left_out_when_asked(self) -> None:
        self.assertNotIn("utils/__tests__/test_tool.py", self.relative(list_audited_files(self.folder, skip_tests=True)))
        self.assertEqual(self.relative(list_audited_files(self.folder, suffixes=(".txt",))), ["notes.txt"])
        self.assertIn("notes.txt", self.relative(list_audited_files(self.folder, suffixes=None)))

    def test_a_folder_inventory_covers_its_audited_files_and_is_written_to_the_file_given(self) -> None:
        items = inventory_items([build_audit_item("n", "q?", "e")], "shop")
        inventory = folder_inventory(self.folder, "shop", items, 1000)
        listed = [entry["path"] for area in inventory["areas"] for entry in area["files"]]
        self.assertEqual(listed, self.relative(list_audited_files(self.folder)))
        with tempfile.TemporaryDirectory() as out_folder:
            out = Path(out_folder) / "inventory.json"
            write_inventory(inventory, out)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8")), json.loads(json.dumps(inventory)))

    def test_files_are_read_by_their_relative_path_and_a_missing_one_has_no_lines(self) -> None:
        files = read_audited_files(self.folder, [self.folder / "README.md"])
        self.assertEqual(files, [("README.md", "text of README.md\n")])
        self.assertEqual(read_lines(self.folder / "README.md"), ["text of README.md"])
        self.assertEqual(read_lines(self.folder / "missing.md"), [])

    def test_items_carry_their_id_and_source(self) -> None:
        items = inventory_items([build_audit_item("n", "q?", "e")], "shop")
        self.assertEqual(items, [{"id": item_id("shop", "n"), "name": "n", "question": "q?", "evidence": "e", "source": "shop"}])

    def test_every_area_gets_every_item_and_its_size(self) -> None:
        items = inventory_items([build_audit_item("n", "q?", "e")], "shop")
        inventory = build_inventory(self.folder, "shop", [("a.md", "12345\n"), ("b.md", "1234567\n")], items, 8)
        self.assertEqual(inventory["module"], "shop")
        self.assertEqual(inventory["folder"], str(self.folder))
        self.assertEqual(len(inventory["areas"]), 2)
        for area in inventory["areas"]:
            self.assertEqual(area["items"], items)
            self.assertEqual(area["chars"], sum(entry["chars"] for entry in area["files"]))
        self.assertEqual(inventory["areas"][0]["files"], [{"path": "a.md", "first_line": 1, "last_line": 1, "chars": 6}])


if __name__ == "__main__":
    unittest.main()
