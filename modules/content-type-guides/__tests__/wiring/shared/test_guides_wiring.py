"""Tests of wiring a temporary profile that loads content-type-guides, a fixture module with guides, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from lib.documents.documents import read_document
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
BRAND = stock_brand()
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / BRAND / "catering-shop"
GUIDES_FOLDER = FIXTURE_MODULE / "content" / "guides"
BACKGROUND_FOLDER = f"documents/{path_key(FIXTURE_MODULE)}/catering"

# CORE - TESTS ---------------------------------------------------------------- #


class GuidesWiringTest(unittest.TestCase):
    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, settings=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules).result

    def test_guides_become_procedures_and_pieces_with_their_input_their_brand_keys_and_their_background_documents(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        written = files_under(wired)
        background = f"{wired}/{BACKGROUND_FOLDER}/pricing-background.md"
        self.assertIn(f"{BACKGROUND_FOLDER}/README.md", written)
        self.assertIn(f"{BACKGROUND_FOLDER}/pricing-background.md", written)
        self.assertIn(f"`{background}`", (wired / BACKGROUND_FOLDER / "README.md").read_text(encoding="utf-8"))
        quote = [path for path in written if Path(path).stem == "catering-quote" or "catering-quote" in Path(path).parts]
        self.assertEqual(len(quote), 1)
        quote_text = (wired / quote[0]).read_text(encoding="utf-8")
        for expected in ("the customer's order", "allowed-tools", f"`{background}`", f"]({background}#bulk)", "`notes.md`"):
            self.assertIn(expected, quote_text)
        for name in ("catering-delivery", "till-closing"):
            self.assertTrue(any(name in Path(path).parts or Path(path).stem == name for path in written), name)
        self.assertFalse(any("oven-cleaning" in path for path in written))

    def test_a_guide_whose_description_is_over_the_limit_is_an_issue_of_its_validator_and_is_not_handed(self) -> None:
        group, _body, _problem = read_document(GUIDES_FOLDER / "catering" / "catering-delivery.md")
        result = self.wire({"limits": {"description_chars": len(group["description"])}})
        found = result.issues.as_dicts()
        self.assertEqual(len(found), 2)
        for name in ("catering-quote", "till-closing"):
            self.assertTrue(any(name in issue["source"] + issue["message"] and "over the limit" in issue["message"] for issue in found), name)
        written = files_under(result.wired_folder)
        self.assertTrue(any("catering-delivery" in path for path in written))
        self.assertFalse(any("catering-quote" in path or "till-closing" in path for path in written))


if __name__ == "__main__":
    unittest.main()
