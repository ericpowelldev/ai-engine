"""Tests of the wiring of content-lookup: a temporary profile that loads it, two fixture modules with content and a procedure, and the agent module of a brand wires with no issue and places the definitions file; and the definitions that the connector writes when a later module replaces an item or a piece loaded on demand takes an entry's place."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.connectors.session_context import ModuleFacts
from baseline.content.entry import Entry
from baseline.contributions.collect import OnDemandPiece
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(MODULE_FOLDER / "__tests__" / "lookup_test_case.py", "content_lookup_test_case", once=True)
lookup = helpers.lookup
definitions = load_python_file(MODULE_FOLDER / "wiring" / "shared" / "definitions.py", "content_lookup_definitions")
# Three modules of the connector's tests, in load order. Their folders need not exist.
GARDEN_MODULES = tuple(ModuleFacts(key, str(helpers.FIXTURES / key), f"garden {key}") for key in ("a", "b", "c"))

# HELPERS ---------------------------------------------------------------- #


def contributions(**given) -> SimpleNamespace:
    """Give contributions of the write phase that hold only what is given, every other kind empty."""
    kinds = {"content": {}, "procedures": {}, "on_demand": (), "replaced_content": {}, "replaced_procedures": (), "replaced_on_demand": ()}
    return SimpleNamespace(**{**kinds, **given})


def procedure(name: str, module: str, body: str) -> SimpleNamespace:
    """Give a procedure with only what the connector reads, started by anyone."""
    return SimpleNamespace(name=name, module=module, description="", body=body, input="", brand_keys={}, started_by=None)


# CORE - TESTS ---------------------------------------------------------------- #


class LookupWiringTest(helpers.WiredGardenCase):
    def test_the_wiring_has_no_issue_and_places_the_definitions_file_by_the_module_key(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        self.assertTrue((self.result.wired_folder / lookup.definitions_path(helpers.MODULE_KEY)).is_file())


class AllDefinitionsTest(unittest.TestCase):
    def test_each_module_s_definition_comes_in_load_order_and_the_one_in_effect_last(self) -> None:
        a, b, c = GARDEN_MODULES
        found = definitions.all_definitions(
            contributions(
                content={"herbs": (Entry("mint", c.key, {"body": "Mint from c."}),)},
                replaced_content={"herbs": (Entry("mint", b.key, {"body": "Mint from b."}), Entry("mint", a.key, {"body": "Mint from a."}))},
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["module_folder"], item["module_label"], item["in_effect"]) for item in found], [(a.folder, a.label, False), (b.folder, b.label, False), (c.folder, c.label, True)])
        self.assertEqual([item["fields"]["body"] for item in found], ["Mint from a.", "Mint from b.", "Mint from c."])

    def test_a_replaced_procedure_and_a_replaced_piece_come_before_the_one_in_effect(self) -> None:
        a, b, c = GARDEN_MODULES
        found = definitions.all_definitions(
            contributions(
                procedures={"wrap": procedure("wrap", b.key, "Wrap from b.")},
                replaced_procedures=(procedure("wrap", a.key, "Wrap from a."),),
                on_demand=(OnDemandPiece("sage", "herbs", c.key, "", "Sage from c.", ()),),
                replaced_on_demand=(OnDemandPiece("sage", "herbs", a.key, "", "Sage from a.", ()),),
            ),
            GARDEN_MODULES,
        )
        self.assertEqual(
            [(item["content_type"], item["name"], item["in_effect"], item["fields"]["body"]) for item in found],
            [(definitions.PROCEDURES_TEXT_TYPE, "wrap", False, "Wrap from a."), (definitions.PROCEDURES_TEXT_TYPE, "wrap", True, "Wrap from b."), ("herbs", "sage", False, "Sage from a."), ("herbs", "sage", True, "Sage from c.")],
        )
        self.assertNotIn("started_by", found[0]["fields"])

    def test_a_replaced_item_with_nothing_in_effect_or_of_the_module_in_effect_is_left_out(self) -> None:
        a, b, _ = GARDEN_MODULES
        found = definitions.all_definitions(
            contributions(
                content={"herbs": (Entry("mint", b.key, {"body": "Mint now."}),)},
                replaced_content={"herbs": (Entry("mint", b.key, {"body": "Mint before."}), Entry("rue", a.key, {"body": "Rue."}))},
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["name"], item["in_effect"], item["fields"]["body"]) for item in found], [("mint", True, "Mint now.")])

    def test_a_piece_loaded_on_demand_takes_an_entry_s_place_only_when_another_module_brings_it(self) -> None:
        a, b, c = GARDEN_MODULES
        found = definitions.all_definitions(
            contributions(
                content={"herbs": (Entry("mint", a.key, {"body": "Mint."}), Entry("basil", a.key, {"body": "Basil."}))},
                on_demand=(
                    OnDemandPiece("mint", "herbs", a.key, "", "Mint.", ()),
                    OnDemandPiece("basil", "herbs", b.key, "", "Basil from b.", ()),
                    OnDemandPiece("sage", "herbs", c.key, "", "Sage.", ("*.herb",)),
                ),
            ),
            GARDEN_MODULES,
        )
        self.assertEqual([(item["name"], item["module_folder"], item["in_effect"]) for item in found], [("mint", a.folder, True), ("basil", b.folder, True), ("sage", c.folder, True)])
        self.assertEqual(found[0]["fields"], {"body": "Mint."})
        self.assertEqual(found[2]["fields"]["filetypes"], ["*.herb"])


if __name__ == "__main__":
    unittest.main()
