"""Tests of the templates that creating a profile and creating a module copy."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest
from pathlib import Path

from baseline.features.modules.declaration import MODULE_FIELDS
from baseline.file_names import MODULE_FILE_NAME, PROFILE_FILE_NAME, TEMPLATES_FOLDER_NAME
from lib.options.options_table import replace_options_table

# CONSTANTS ---------------------------------------------------------------- #

TEMPLATES = Path(__file__).resolve().parents[4] / TEMPLATES_FOLDER_NAME
PROFILE = TEMPLATES / "profile"
MODULE = TEMPLATES / "module"

# HELPERS ---------------------------------------------------------------- #


def read_object(path: Path) -> dict:
    """Read a template file that must be a JSON object."""
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict), f"{path.name} is not an object"
    return value


# CORE - TEMPLATES TESTS ---------------------------------------------------------------- #


class ProfileTemplateTest(unittest.TestCase):
    def test_profile_json_has_an_empty_name_and_description_and_nothing_else_to_lay_over_what_it_inherits(self):
        self.assertEqual(read_object(PROFILE / PROFILE_FILE_NAME), {"name": "", "description": ""})


class ModuleTemplateTest(unittest.TestCase):
    def test_every_field_of_module_json_is_a_known_one_in_its_order_and_left_empty(self):
        module = read_object(MODULE / MODULE_FILE_NAME)
        self.assertEqual(list(module), [field for field in MODULE_FIELDS if field in module])
        self.assertLessEqual({"engine_version", "name"}, set(module))
        self.assertFalse(any(module.values()))

    def test_the_list_of_audit_items_is_empty(self):
        self.assertEqual(json.loads((MODULE / "audit" / "items.json").read_text(encoding="utf-8")), [])

    def test_maintenance_has_its_four_headings(self):
        text = (MODULE / "MAINTENANCE.md").read_text(encoding="utf-8")
        headings = [line for line in text.splitlines() if line.startswith("## ")]
        self.assertEqual(len(headings), 4)

    def test_the_readme_has_a_title_and_a_current_table_of_no_options(self):
        text = (MODULE / "README.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# "))
        self.assertEqual(replace_options_table(text, {}), text)


if __name__ == "__main__":
    unittest.main()
