"""Tests of the wiring of the feature `lookup`: a temporary profile that loads it, two fixture modules with content and a skill, and the agent module of a brand wires with no issue and places the definitions file; and the definitions that the connector writes when a later module replaces an item or a skill takes an entry's place."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.session_context import ModuleFacts
from baseline.features.content.entry import Entry
from baseline.features.content.collect import Skill
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(MODULE_FOLDER / "__tests__" / "features" / "lookup" / "lookup_test_case.py", "content_lookup_test_case", once=True)
lookup = helpers.lookup
definitions = wiring_file(MODULE_FOLDER, "lookup", "shared", "definitions")
# Three modules of the connector's tests, in load order. Their folders need not exist.
GARDEN_MODULES = tuple(ModuleFacts(key, str(helpers.FIXTURES / key), f"garden {key}") for key in ("a", "b", "c"))

# HELPERS ---------------------------------------------------------------- #


def texts(**given) -> SimpleNamespace:
    """Give texts of the write phase that hold only what is given, every other kind empty."""
    kinds = {"content": {}, "skills": {}, "replaced_content": {}, "replaced_skills": ()}
    return SimpleNamespace(**{**kinds, **given})


def skill(name: str, module: str, body: str, content_type: str = "skills", filetypes: tuple = ()) -> Skill:
    """Give a skill with no description."""
    return Skill(name, module, "", body, content_type=content_type, filetypes=filetypes)


# CORE - TESTS ---------------------------------------------------------------- #


class LookupWiringTest(helpers.WiredGardenCase):
    def test_the_wiring_has_no_issue_and_places_the_definitions_file_by_the_module_key(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        self.assertTrue((self.result.wired_folder / read_places(self.result.wired_folder).wired_module_file(helpers.MODULE_KEY, lookup.DEFINITIONS_FILE_NAME)).is_file())


class AllDefinitionsTest(unittest.TestCase):
    def test_each_module_s_definition_comes_in_load_order_and_the_one_in_effect_last(self) -> None:
        a, b, c = GARDEN_MODULES
        found = definitions.all_definitions(
            texts(
                content={"herbs": (Entry("mint", c.key, {"body": "Mint from c."}),)},
                replaced_content={"herbs": (Entry("mint", b.key, {"body": "Mint from b."}), Entry("mint", a.key, {"body": "Mint from a."}))},
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["module_folder"], item["module_label"], item["in_effect"]) for item in found], [(a.folder, a.label, False), (b.folder, b.label, False), (c.folder, c.label, True)])
        self.assertEqual([item["fields"]["body"] for item in found], ["Mint from a.", "Mint from b.", "Mint from c."])

    def test_a_replaced_skill_comes_before_the_one_in_effect(self) -> None:
        a, b, _ = GARDEN_MODULES
        found = definitions.all_definitions(texts(skills={"wrap": skill("wrap", b.key, "Wrap from b.")}, replaced_skills=(skill("wrap", a.key, "Wrap from a."),)), GARDEN_MODULES)
        self.assertEqual(
            [(item["content_type"], item["name"], item["in_effect"], item["fields"]["body"]) for item in found],
            [("skills", "wrap", False, "Wrap from a."), ("skills", "wrap", True, "Wrap from b.")],
        )

    def test_a_replaced_item_with_nothing_in_effect_or_of_the_module_in_effect_is_left_out(self) -> None:
        a, b, _ = GARDEN_MODULES
        found = definitions.all_definitions(
            texts(
                content={"herbs": (Entry("mint", b.key, {"body": "Mint now."}),)},
                replaced_content={"herbs": (Entry("mint", b.key, {"body": "Mint before."}), Entry("rue", a.key, {"body": "Rue."}))},
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["name"], item["in_effect"], item["fields"]["body"]) for item in found], [("mint", True, "Mint now.")])

    def test_a_skill_takes_an_entry_s_place_only_when_another_module_brings_it(self) -> None:
        a, b, c = GARDEN_MODULES
        found = definitions.all_definitions(
            texts(
                content={"herbs": (Entry("mint", a.key, {"body": "Mint."}), Entry("basil", a.key, {"body": "Basil."}))},
                skills={
                    "mint": skill("mint", a.key, "Mint.", "herbs"),
                    "basil": skill("basil", b.key, "Basil from b.", "herbs"),
                    "sage": skill("sage", c.key, "Sage.", "herbs", ("*.herb",)),
                },
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["name"], item["module_folder"], item["in_effect"]) for item in found], [("mint", a.folder, True), ("basil", b.folder, True), ("sage", c.folder, True)])
        self.assertEqual(found[0]["fields"], {"body": "Mint."})
        self.assertEqual(found[2]["fields"]["filetypes"], ["*.herb"])


if __name__ == "__main__":
    unittest.main()
