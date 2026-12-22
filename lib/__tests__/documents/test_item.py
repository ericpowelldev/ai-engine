"""Tests of the reader of an item that is a folder, and of the fields of a skill read from one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Dict

from lib.documents.item import SHARED_FOLDER, description_problem, description_warning, read_item, read_shared
from lib.documents.routing import ROUTING_LISTS, brand_keys_of
from lib.documents.skill_item import skill_fields
from lib.forms.skill import TRIGGERED_BY_ANY, TRIGGERED_BY_VALUES

# CONSTANTS ---------------------------------------------------------------- #

README = "---\ndescription: Bake the bread.\n---\n\nBake it.\n"

# CORE - ITEM TESTS ---------------------------------------------------------------- #


class ItemTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, files: Dict[str, str], name: str = "bake") -> Path:
        """Write the files of an item and give its folder."""
        folder = self.root / name
        folder.mkdir()
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text, encoding="utf-8")
        return folder


class ReadItemTest(ItemTestCase):
    def test_an_item_gives_its_frontmatter_its_body_its_documents_and_its_scripts(self) -> None:
        folder = self.write({"README.md": README, "oven.md": "Hot.\n", "dough.md": "Wet.", "scripts/time.py": "", "scripts/lib/clock.sh": "", ".hidden": "", "scripts/__pycache__/time.pyc": ""})
        item, problems = read_item(folder)
        self.assertEqual(problems, [])
        self.assertEqual((item.name, item.folder, item.frontmatter, item.body), ("bake", folder, {"description": "Bake the bread."}, "Bake it."))
        self.assertEqual({name: text.strip() for name, text in item.documents.items()}, {"dough": "Wet.", "oven": "Hot."})
        self.assertEqual(item.scripts, ("scripts/lib/clock.sh", "scripts/time.py"))

    def test_an_item_whose_readme_cannot_be_used_is_no_item_with_one_problem(self) -> None:
        cases = {"empty": {}, "bare": {"README.md": "Bake it."}, "open": {"README.md": "---\ndescription: x\n"}, "flow--bake": {"README.md": README}, "~bake": {"README.md": README}}
        for name, files in cases.items():
            with self.subTest(name=name):
                item, problems = read_item(self.write(files, name))
                self.assertIsNone(item)
                self.assertEqual(len(problems), 1)
        self.assertIsNone(read_item(self.root / "bare" / "README.md")[0])

    def test_a_file_out_of_the_form_is_a_problem_and_is_left_out(self) -> None:
        item, problems = read_item(self.write({"README.md": README, "oven.json": "{}", "loaf.md": README, "a--b.md": "x", "fine.md": "x"}))
        self.assertEqual(list(item.documents), ["fine"])
        self.assertEqual([problem.split(":")[0] for problem in problems], ["a--b.md", "loaf.md", "oven.json"])

    def test_a_markdown_file_deeper_than_beside_the_readme_is_a_problem_and_is_left_out(self) -> None:
        item, problems = read_item(self.write({"README.md": README, "notes/dough.md": "Wet."}))
        self.assertEqual(item.documents, {})
        self.assertEqual([problem.split(":")[0] for problem in problems], ["notes/dough.md"])

    def test_a_folder_read_apart_is_left_to_the_content_type(self) -> None:
        item, problems = read_item(self.write({"README.md": README, "skills/plan/README.md": README, "skills/plan/data.json": ""}), apart=("skills",))
        self.assertEqual((item.documents, problems), ({}, []))


class ReadSharedTest(ItemTestCase):
    def test_the_documents_directly_in_the_folder_are_read_and_every_other_file_is_a_problem(self) -> None:
        folder = self.write({"oven.md": "Hot.", "prices.csv": "a,b", "loaf.md": README, "notes/dough.md": "Wet.", "a--b.md": "x"}, SHARED_FOLDER)
        documents, problems = read_shared(folder)
        self.assertEqual(documents, {"oven": "Hot."})
        self.assertEqual([problem.split(":")[0] for problem in problems], ["a--b.md", "loaf.md", "notes/dough.md", "prices.csv"])

    def test_a_missing_folder_has_no_documents_and_no_problem(self) -> None:
        self.assertEqual(read_shared(self.root / SHARED_FOLDER), ({}, []))


class SkillFieldsTest(ItemTestCase):
    def fields(self, frontmatter: str):
        """Read the fields of a skill whose frontmatter holds the given lines beside its description."""
        folder = self.write({"README.md": f"---\ndescription: Bake the bread.\n{frontmatter}\n---\nBake it.", "oven.md": "Hot."}, f"skill{len(list(self.root.iterdir()))}")
        return skill_fields(read_item(folder)[0])

    def test_a_missing_field_takes_its_plain_case(self) -> None:
        fields, problem = self.fields("")
        self.assertIsNone(problem)
        self.assertEqual((fields["triggered_by"], fields["input"], fields["filetypes"], fields["wiring"]), (TRIGGERED_BY_ANY, "", [], {}))
        self.assertEqual((fields["body"], fields["documents"]), ("Bake it.", {"oven": "Hot."}))

    def test_each_value_of_triggered_by_is_kept(self) -> None:
        for value in TRIGGERED_BY_VALUES:
            with self.subTest(value=value):
                self.assertEqual(self.fields(f"triggered_by: {value}")[0]["triggered_by"], value)

    def test_each_wrong_field_is_named(self) -> None:
        for name, line in {"triggered_by": "triggered_by: sometimes", "input": 'input: ["x"]', "wiring": "wiring:\n  platforms: mac", "filetypes": 'filetypes: ["./*.py"]'}.items():
            with self.subTest(name=name):
                fields, problem = self.fields(line)
                self.assertIsNone(fields)
                self.assertIn(name, problem)

    def test_a_description_over_its_cap_is_a_warning_and_no_fault_of_the_form(self) -> None:
        frontmatter = {"description": "abcd"}
        self.assertIsNone(description_problem(frontmatter))
        self.assertIn("description", description_warning(frontmatter, 3, None))
        for cap in (4, None):
            self.assertIsNone(description_warning(frontmatter, cap, None))
        self.assertIsNone(description_warning({"description": 12345}, 3, None))

    def test_brand_keys_are_the_keys_that_are_no_routing_list(self) -> None:
        self.assertEqual(brand_keys_of({ROUTING_LISTS[0]: ["main"], "brandx": {"model": "small"}}), {"brandx": {"model": "small"}})


if __name__ == "__main__":
    unittest.main()
