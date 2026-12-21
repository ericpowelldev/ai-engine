"""Tests of the templates that creating a profile and creating a module copy."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest
from pathlib import Path

from baseline.file_names import ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME, TEMPLATES_FOLDER_NAME
from lib.options.options_table import END_LINE, START_LINE

# CONSTANTS ---------------------------------------------------------------- #

TEMPLATES = Path(__file__).resolve().parents[3] / TEMPLATES_FOLDER_NAME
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
    def test_profile_json_has_an_empty_name_and_description_and_no_brands(self):
        profile = read_object(PROFILE / PROFILE_FILE_NAME)
        self.assertEqual((profile["name"], profile["description"], profile["brands"]), ("", "", []))
        self.assertNotIn("extends", profile)

    def test_load_order_is_an_empty_list_of_modules(self):
        self.assertEqual(read_object(PROFILE / LOAD_ORDER_FILE_NAME)["modules"], [])

    def test_the_envs_file_has_empty_envs_no_settings_and_no_list_that_would_replace_an_inherited_one(self):
        config = read_object(PROFILE / ENVS_FILE_NAME)
        self.assertNotIn("modules", config)
        self.assertEqual(config["envs"], {})
        self.assertNotIn("secret_envs", config)


class ModuleTemplateTest(unittest.TestCase):
    def test_module_json_has_its_five_fields_in_order_with_the_name_and_engine_version_left_empty(self):
        module = read_object(MODULE / MODULE_FILE_NAME)
        self.assertEqual(list(module), ["name", "engine_version", "options", "content_types", "scripts"])
        self.assertEqual((module["name"], module["engine_version"]), ("", ""))
        self.assertEqual((module["options"], module["content_types"], module["scripts"]), ({}, [], {}))

    def test_audit_items_are_an_empty_list(self):
        self.assertEqual(json.loads((MODULE / "audit" / "items.json").read_text(encoding="utf-8")), [])

    def test_maintenance_has_its_four_headings(self):
        text = (MODULE / "MAINTENANCE.md").read_text(encoding="utf-8")
        headings = [line for line in text.splitlines() if line.startswith("## ")]
        self.assertEqual(len(headings), 4)

    def test_the_readme_has_a_title_options_and_the_table_markers(self):
        lines = (MODULE / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[0].startswith("# "))
        self.assertEqual([line for line in lines if line.startswith("## ")], ["## Options"])
        self.assertEqual(lines.count(START_LINE), 1)
        self.assertEqual(lines.count(END_LINE), 1)
        self.assertLess(lines.index(START_LINE), lines.index(END_LINE))


if __name__ == "__main__":
    unittest.main()
