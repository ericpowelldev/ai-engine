"""Tests of wiring a temporary profile that loads the module content with only its feature `skills` on, a fixture module with skills, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, module_source, stock_brand, wire_temporary_profile, write_json, write_text
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.documents.documents import read_document
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = stock_brand()
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "skills" / "wiring"
SKILLS_MODULE = FIXTURES / BRAND / "catering-shop"
AMENDMENTS_MODULE = FIXTURES / "shared" / "discounts"
SKILLS_FOLDER = SKILLS_MODULE / "content" / "skills"
FEATURE = "skills"
OTHER_FEATURES = [name for name in json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["features"] if name != FEATURE]

# HELPERS ---------------------------------------------------------------- #


def skill(body: str) -> str:
    """Give the `README.md` of a skill with a body."""
    return f"---\ndescription: Work in the shop.\n---\n\n{body}\n"


def documents_of(result: WireProfileResult, module: Path) -> str:
    """Give the place of a module's document copies in the wired folder."""
    return read_places(result.wired_folder).wired_documents_folder(path_key(module))


def copies_of(result: WireProfileResult) -> str:
    """Give the place of the copies of the fixture skill's documents."""
    return f"{documents_of(result, SKILLS_MODULE)}/skills/catering-quote"


# CORE - TESTS ---------------------------------------------------------------- #


class SkillsWiringTest(unittest.TestCase):
    def wire(self, *extra: Path, limits: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the skills of the fixture module and the given modules after it."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        options = {"features": {name: False for name in OTHER_FEATURES if not (limits and name == "budgets")}}
        modules = [LoadedModule(MODULE_FOLDER, options=options), *(LoadedModule(folder) for folder in (SKILLS_MODULE, *extra, agent_module_folder(BRAND)))]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, limits={FEATURE: limits or {}}).result

    def quote_text(self, result: WireProfileResult) -> str:
        """Read the one wired file of the skill `catering-quote`, beside the copies of its documents."""
        [path] = [path for path in files_under(result.wired_folder) if "catering-quote" in path and not path.startswith(copies_of(result))]
        return (result.wired_folder / path).read_text(encoding="utf-8")

    def test_a_skill_is_wired_with_its_fields_and_each_pointer_to_a_document_as_the_path_of_its_copy(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        prices, form = (f"{result.wired_folder}{os.sep}{copies_of(result)}/{name}.md" for name in ("prices", "form"))
        quote = self.quote_text(result)
        for expected in ("the customer's order", "allowed-tools", f"`{prices}`", f"]({prices}#bulk)", f"form of {form}.", "`notes.md`"):
            self.assertIn(expected, quote)
        self.assertIn(f"`{form}`", Path(prices).read_text(encoding="utf-8"))
        self.assertFalse(any("oven-cleaning" in path for path in files_under(result.wired_folder)))

    def test_another_text_reaches_the_copy_by_the_path_of_the_source_and_not_by_its_name(self) -> None:
        result = self.wire()
        written = "".join((result.wired_folder / path).read_text(encoding="utf-8") for path in files_under(result.wired_folder) if "till-closing" in Path(path).parts)
        self.assertIn(f"The prices are in {result.wired_folder}{os.sep}{copies_of(result)}/prices.md, not in `prices.md`.", written)

    def test_an_amendment_changes_a_skill_or_a_document_and_its_pointers_lead_to_the_copies(self) -> None:
        result = self.wire(AMENDMENTS_MODULE)
        self.assertEqual(result.issues.as_dicts(), [])
        prices = f"{result.wired_folder}{os.sep}{copies_of(result)}/prices.md"
        self.assertIn(f"See {prices} and `{prices}` for the rest.", self.quote_text(result))
        self.assertIn("Round the discount down.", Path(prices).read_text(encoding="utf-8"))
        for path in files_under(result.wired_folder):
            if path.endswith(".md"):
                self.assertNotIn(str(SKILLS_FOLDER), (result.wired_folder / path).read_text(encoding="utf-8"), path)

    def test_the_load_of_an_amended_document_states_the_characters_that_the_amendment_added(self) -> None:
        result = self.wire(AMENDMENTS_MODULE, limits={"description": 10_000})
        [file] = [path for path in files_under(result.wired_folder) if Path(path).name == "loads.json"]
        loads = json.loads((result.wired_folder / file).read_text(encoding="utf-8"))["loads"]
        [document] = [load for load in loads if load["path"] == f"{copies_of(result)}/prices.md"]
        self.assertGreater(document["added_chars"], 0)

    def test_a_skill_over_the_cap_of_its_content_type_is_an_issue_and_is_still_handed(self) -> None:
        shorter = read_document(SKILLS_FOLDER / "till-closing" / "README.md")[0]["description"]
        result = self.wire(limits={"description": len(shorter)})
        # The feature `budgets` brings a skill of its own, which the low cap reports too.
        [message] = [issue["message"] for issue in result.issues.as_dicts() if module_source(SKILLS_MODULE) in issue["message"]]
        self.assertIn("catering-quote", message)
        self.assertIn("over the soft cap", message)
        self.assertTrue(any("catering-quote" in path for path in files_under(result.wired_folder)))


class SharedDocumentsTest(unittest.TestCase):
    """The documents that the skills of one module share."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def module(self, name: str, files: Dict[str, str]) -> Path:
        """Write a module with the given files of its content."""
        folder = self.root / "modules" / name
        write_json(folder / "module.json", {"name": name, "options": {}})
        for path, text in files.items():
            write_text(folder / "content" / path, text)
        return folder

    def wire(self, *modules: Path) -> WireProfileResult:
        """Wire a profile with the given modules."""
        options = {"features": {name: False for name in OTHER_FEATURES}}
        return wire_temporary_profile(self.root / "profile", BRAND, [LoadedModule(MODULE_FOLDER, options=options), *(LoadedModule(folder) for folder in (*modules, agent_module_folder(BRAND)))]).result

    def skill_text(self, result: WireProfileResult, name: str) -> str:
        """Read the wired file of a skill."""
        [path] = [path for path in files_under(result.wired_folder) if name in Path(path).parts]
        return (result.wired_folder / path).read_text(encoding="utf-8")

    def copies(self, result: WireProfileResult) -> Dict[str, str]:
        """Give the text of each copy of a document by its path."""
        return {path: (result.wired_folder / path).read_text(encoding="utf-8") for path in files_under(result.wired_folder) if path.startswith("engine/documents/")}

    def test_two_skills_share_one_copy_and_an_unused_document_has_none(self) -> None:
        shop = self.module("shop", {
            "skills/till/README.md": skill("Read {{FILE:~shared/prices.md}}."),
            "skills/quote/README.md": skill("See {{FILE:~shared/prices.md}} and {{INCLUDE:~shared/rounding.md#Down}}"),
            "skills/~shared/prices.md": "Taxes are in `taxes.md`.",
            "skills/~shared/taxes.md": "None.",
            "skills/~shared/rounding.md": "# Down\n\nRound down.\n",
        })
        result = self.wire(shop)
        self.assertEqual(result.issues.as_dicts(), [])
        folder = f"{documents_of(result, shop)}/skills/~shared"
        copies = self.copies(result)
        self.assertEqual(sorted(copies), [f"{folder}/prices.md", f"{folder}/taxes.md"])
        self.assertIn(f"Read {result.wired_folder}{os.sep}{folder}/prices.md.", self.skill_text(result, "till"))
        self.assertIn(f"See {result.wired_folder}{os.sep}{folder}/prices.md and Round down.", self.skill_text(result, "quote"))
        self.assertIn(f"`{result.wired_folder}{os.sep}{folder}/taxes.md`", copies[f"{folder}/prices.md"])

    def test_an_amendment_changes_a_shared_document_and_may_point_to_another(self) -> None:
        shop = self.module("shop", {
            "skills/till/README.md": skill("Read {{FILE:~shared/prices.md}}."),
            "skills/~shared/prices.md": "<!-- amendable: Discount -->\nNone.\n<!-- /amendable -->",
            "skills/~shared/taxes.md": "None.",
        })
        discounts = self.module("discounts", {"amendments/~shared--prices.md": "## Discount (replaces)\n\nSee {{FILE:~shared/taxes.md}}.\n"})
        result = self.wire(shop, discounts)
        self.assertEqual((result.issues.as_dicts(), result.unapplied_amendments), ([], []))
        folder = f"{documents_of(result, shop)}/skills/~shared"
        copies = self.copies(result)
        self.assertIn(f"See {result.wired_folder}{os.sep}{folder}/taxes.md.", copies[f"{folder}/prices.md"])
        self.assertNotIn("None.", copies[f"{folder}/prices.md"])
        self.assertIn(f"{folder}/taxes.md", copies)

    def test_a_pointer_to_no_document_and_a_file_that_is_none_are_issues(self) -> None:
        result = self.wire(self.module("shop", {"skills/till/README.md": skill("Read {{FILE:~shared/prices.md}}."), "skills/~shared/prices.csv": "a,b"}))
        self.assertEqual(sorted(issue["source"].split()[-1] for issue in result.issues.as_dicts()), ["skills/till", "skills/~shared"])
        self.assertEqual(self.copies(result), {})

    def test_a_skill_that_replaces_another_reads_the_folder_of_its_own_module(self) -> None:
        shop, market = (self.module(name, {"skills/till/README.md": skill("Read {{FILE:~shared/prices.md}}."), "skills/~shared/prices.md": f"Prices of the {name}."}) for name in ("shop", "market"))
        result = self.wire(shop, market)
        path = f"{documents_of(result, market)}/skills/~shared/prices.md"
        self.assertEqual(list(self.copies(result)), [path])
        self.assertIn("Prices of the market.", self.copies(result)[path])
        self.assertIn(f"{result.wired_folder}{os.sep}{path}", self.skill_text(result, "till"))

    def test_a_skill_of_a_module_without_the_folder_has_an_issue_for_its_pointer_alone(self) -> None:
        shop = self.module("shop", {"skills/till/README.md": skill("Read {{FILE:~shared/prices.md}}."), "skills/~shared/prices.md": "One."})
        plain = self.module("plain", {"skills/sweep/README.md": skill("Read {{FILE:~shared/prices.md}}."), "skills/mop/README.md": skill("Mop.")})
        [issue] = self.wire(shop, plain).issues.as_dicts()
        self.assertIn("skills/sweep", issue["source"])


if __name__ == "__main__":
    unittest.main()
