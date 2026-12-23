"""Tests of the audit `module_names`: the label of a module in code is a finding anywhere, and a content-type is one in the baseline and the library, unless the code shows that the word names something else."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

module_names = import_module_file(RULES_FOLDER / "module_names.py")

# CONSTANTS ---------------------------------------------------------------- #

LABELS = ("shop-oven", "till", "")
CONTENT_TYPES = ("recipes", "daily-notes")

LABEL_USES = (
    'found = module.name == "shop-oven"',
    'modules = {"shop-oven": folder}',
    'found = module.name == "till"',
    'found = module.label in ("till", "other")',
    'MODULE_NAME = "till"',
)
NO_LABEL_USES = (
    '"""The shop-oven module."""',
    'print("till")',
    'kind = "till" if open else ""',
    'line = f"{place}shop-oven"',
    'name = "shop-ovens"',
)

TYPE_USES = (
    'found = value == "recipes"',
    'entries = content["recipes"]',
    'entries = self.content.get("recipes", ())',
    'entries = fields_by_type["recipes"]',
    'handled = ("bread", "daily-notes")',
    'RECIPES = "recipes"',
    'RECIPES_CONTENT_TYPE = "recipes"',
    'DEFAULT_TYPE = "recipes"',
    'folder = root / "content/recipes"',
    'folder = f"{root}" + "/content/daily-notes/monday"',
)
OTHER_WORDS = (
    'RECIPES_FIELD = "recipes"',
    'RECIPES_KEY: str = "recipes"',
    'recipes = fields["recipes"]',
    'recipes = entry.frontmatter.get("recipes", [])',
    'STARTED_BY_AGENT = "agent"\nSTARTED_BY_RECIPES = "recipes"',
    'line = "the recipes of a day"',
    'folder = root / "contents/recipes"',
)

# HELPERS ---------------------------------------------------------------- #


def lines_of(text: str, place: str) -> List[int]:
    """Give the lines of the findings on a file of a text at a place under an engine's root."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        path = root / place
        path.parent.mkdir(parents=True)
        path.write_text(text + "\n", encoding="utf-8")
        return [finding.line for finding in module_names.module_name_findings([path], root, root, LABELS, CONTENT_TYPES)]


# CORE - TESTS ---------------------------------------------------------------- #


class LabelsTest(unittest.TestCase):
    def test_a_label_of_several_words_is_found_and_one_plain_word_where_the_code_speaks_of_a_module(self) -> None:
        for text in LABEL_USES:
            with self.subTest(text):
                self.assertEqual(lines_of(text, "modules/shop/features/open.py"), [1])

    def test_a_docstring_a_longer_text_and_a_plain_word_elsewhere_are_no_label(self) -> None:
        for text in NO_LABEL_USES:
            with self.subTest(text):
                self.assertEqual(lines_of(text, "modules/shop/features/open.py"), [])

    def test_a_test_names_what_it_needs(self) -> None:
        self.assertEqual(lines_of(LABEL_USES[0], "modules/shop/__tests__/test_open.py"), [])


class ContentTypesTest(unittest.TestCase):
    def test_a_content_type_is_found_in_the_baseline_and_the_library_and_allowed_in_a_module(self) -> None:
        for text in TYPE_USES:
            with self.subTest(text):
                self.assertEqual(lines_of(text, "baseline/features/read.py"), [1])
        self.assertEqual(lines_of(TYPE_USES[0], "lib/names/names.py"), [1])
        self.assertEqual(lines_of(TYPE_USES[0], "modules/shop/features/open.py"), [])

    def test_a_word_that_the_code_shows_to_be_a_field_or_another_value_is_no_content_type(self) -> None:
        for text in OTHER_WORDS:
            with self.subTest(text):
                self.assertEqual(lines_of(text, "lib/forms/recipe.py"), [])


if __name__ == "__main__":
    unittest.main()
