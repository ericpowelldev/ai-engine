"""Tests of wiring a temporary profile that loads worker-tiers, a fixture module that hands parts for a worker, and the agent module of the brand Claude, on a temporary engine root and a temporary home: the workers' definition files, the parts each tier carries, the model and effort of each tier, and the guidance in the always-on text."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_WRITE, load_wiring
from baseline.issues.issues import Issues
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "packing-list"
INSTRUCTION_FILE = "CLAUDE.md"
AGENTS_FOLDER = "agents"
NOTES_TEXT = "Pack the tent poles last."
TERMS_TEXT = "- fly: the outer sheet of a tent."
SMALLEST, LARGEST = WORKER_TIERS[0], WORKER_TIERS[-1]
MIDDLE = WORKER_TIERS[len(WORKER_TIERS) // 2]

# HELPERS ---------------------------------------------------------------- #


def wiring_files():
    """Load this module's wiring for the brand and give its files of definitions, of tier models, and of guidance."""
    wirings = load_wiring([SimpleNamespace(name=MODULE_FOLDER.name, folder=str(MODULE_FOLDER))], BRAND, Issues())
    definitions = importlib.import_module(wirings[0].connectors[PHASE_WRITE][0].function.__module__)
    package = definitions.__name__.rsplit(".", 2)[0]
    return definitions, importlib.import_module(f"{package}.{BRAND}.tier_models"), importlib.import_module(f"{package}.shared.tier_guidance")


def front_value(text: str, key: str) -> Optional[str]:
    """Read one line of a definition's frontmatter, or None when it has none."""
    head = text.split("---")[1]
    for line in head.splitlines():
        if line.startswith(f"{key}: "):
            return line[len(key) + 2:]
    return None


# VARIABLES ---------------------------------------------------------------- #

DEFINITIONS, TIER_MODELS, TIER_GUIDANCE = wiring_files()
WORKER_FILES = {tier: DEFINITIONS.WORKER_FILE.format(tier=tier) for tier in WORKER_TIERS}

# CORE - TESTS ---------------------------------------------------------------- #


class WorkersWiringTest(unittest.TestCase):
    def wire(self, settings: dict, fixture_settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module and of the fixture module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(FIXTURE_MODULE, settings=fixture_settings or {}),
            LoadedModule(MODULE_FOLDER, settings=settings),
            LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="camping").result

    def definitions(self, result: WireProfileResult) -> Dict[str, str]:
        """Read every written definition file by its path in the wired folder."""
        folder = result.wired_folder / AGENTS_FOLDER
        return {path.relative_to(result.wired_folder).as_posix(): path.read_text(encoding="utf-8") for path in folder.glob("*.md")} if folder.is_dir() else {}

    # The Definitions //

    def test_each_tier_and_the_explorer_get_a_definition_with_the_tiers_model_and_no_issues(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        self.assertEqual(set(files), set(WORKER_FILES.values()) | {DEFINITIONS.EXPLORER_FILE})
        for tier in WORKER_TIERS:
            text = files[WORKER_FILES[tier]]
            self.assertEqual(front_value(text, "name"), DEFINITIONS.WORKER_NAME.format(tier=tier))
            self.assertEqual(front_value(text, "model"), TIER_MODELS.DEFAULT_TIER_MODELS[tier]["model"])
            self.assertEqual(front_value(text, "effort"), TIER_MODELS.DEFAULT_TIER_MODELS[tier]["effort"] or None)
        explorer = files[DEFINITIONS.EXPLORER_FILE]
        self.assertEqual(front_value(explorer, "name"), DEFINITIONS.EXPLORER_NAME)
        self.assertEqual(front_value(explorer, "model"), TIER_MODELS.DEFAULT_TIER_MODELS[TIER_GUIDANCE.EXPLORER_TIER]["model"])

    def test_no_worker_starts_a_worker_and_the_explorer_cannot_write(self) -> None:
        files = self.definitions(self.wire({}))
        self.assertEqual(front_value(files[WORKER_FILES[MIDDLE]], "disallowedTools").split(", "), ["Agent"])
        self.assertTrue({"Agent", "Edit", "NotebookEdit", "Write"} <= set(front_value(files[DEFINITIONS.EXPLORER_FILE], "disallowedTools").split(", ")))

    def test_each_tier_carries_the_parts_of_its_content_types_in_the_order_handed(self) -> None:
        result = self.wire({"tier_content_types": {SMALLEST: ["notes"], LARGEST: ["terms", "notes"]}})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        smallest, largest, middle = files[WORKER_FILES[SMALLEST]], files[WORKER_FILES[LARGEST]], files[WORKER_FILES[MIDDLE]]
        self.assertTrue(NOTES_TEXT in smallest and TERMS_TEXT not in smallest)
        self.assertLess(largest.index(NOTES_TEXT), largest.index(TERMS_TEXT))
        self.assertTrue(NOTES_TEXT not in middle and TERMS_TEXT not in middle)
        self.assertIn(NOTES_TEXT, files[DEFINITIONS.EXPLORER_FILE])

    def test_a_malformed_part_is_an_issue_and_the_others_are_carried(self) -> None:
        result = self.wire({"tier_content_types": {LARGEST: ["notes", "terms"]}}, {"hand_malformed_part": True})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        largest = self.definitions(result)[WORKER_FILES[LARGEST]]
        self.assertTrue(NOTES_TEXT in largest and TERMS_TEXT in largest)

    def test_an_unusable_option_tier_content_types_writes_no_worker(self) -> None:
        for option in ([], {"huge": ["notes"]}, {SMALLEST: "notes"}):
            with self.subTest(option=option):
                result = self.wire({"tier_content_types": option})
                self.assertEqual((self.definitions(result), len(result.issues.as_dicts())), ({}, 1))

    # The Brand's Group Of Tiers //

    def test_the_brands_group_lays_over_the_defaults_and_another_brands_group_is_ignored(self) -> None:
        brand_tiers = {BRAND: {MIDDLE: {"model": "chosen-model"}, LARGEST: {"effort": ""}}, "other": {SMALLEST: {"model": "ignored"}}}
        result = self.wire({"brand_tiers": brand_tiers})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        self.assertEqual(front_value(files[WORKER_FILES[MIDDLE]], "model"), "chosen-model")
        self.assertEqual(front_value(files[WORKER_FILES[MIDDLE]], "effort"), TIER_MODELS.DEFAULT_TIER_MODELS[MIDDLE]["effort"] or None)
        self.assertIsNone(front_value(files[WORKER_FILES[LARGEST]], "effort"))
        self.assertEqual(front_value(files[WORKER_FILES[SMALLEST]], "model"), TIER_MODELS.DEFAULT_TIER_MODELS[SMALLEST]["model"])

    def test_a_tier_with_an_unusable_entry_gets_no_worker_and_one_issue(self) -> None:
        result = self.wire({"brand_tiers": {BRAND: {MIDDLE: {"effort": "extreme"}}}})
        files = self.definitions(result)
        self.assertNotIn(WORKER_FILES[MIDDLE], files)
        self.assertEqual(len(files), len(WORKER_TIERS))
        issues = result.issues.as_dicts()
        self.assertEqual(len(issues), 1)
        self.assertIn(MIDDLE, issues[0]["message"])

    def test_an_unusable_smallest_tier_leaves_out_the_explorer_too(self) -> None:
        files = self.definitions(self.wire({"brand_tiers": {BRAND: {SMALLEST: {"model": ""}}}}))
        self.assertFalse({WORKER_FILES[SMALLEST], DEFINITIONS.EXPLORER_FILE} & set(files))

    def test_a_name_that_is_no_tier_in_the_brands_group_is_an_issue(self) -> None:
        result = self.wire({"brand_tiers": {BRAND: {"huge": {"model": "x"}}}})
        self.assertEqual(len(self.definitions(result)), len(WORKER_TIERS) + 1)
        self.assertEqual(len(result.issues.as_dicts()), 1)

    # The Guidance //

    def test_the_guidance_reaches_the_always_on_text_with_each_tier(self) -> None:
        text = (self.wire({}).wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn(TIER_GUIDANCE.GUIDANCE_HEADING, text)
        for tier in WORKER_TIERS:
            self.assertIn(f"- `{tier}`: {TIER_GUIDANCE.TIER_PURPOSES[tier]}.", text)

    def test_a_place_that_is_no_whole_number_hands_no_guidance_with_an_issue(self) -> None:
        result = self.wire({"place": "first"})
        self.assertFalse((result.wired_folder / INSTRUCTION_FILE).exists())
        self.assertEqual(len(result.issues.as_dicts()), 1)


class TierModelsTest(unittest.TestCase):
    def test_the_defaults_give_each_tier_a_usable_entry(self) -> None:
        self.assertEqual(set(TIER_MODELS.DEFAULT_TIER_MODELS), set(WORKER_TIERS))
        for entry in TIER_MODELS.DEFAULT_TIER_MODELS.values():
            self.assertIsNone(TIER_MODELS.tier_entry_problem(entry))


if __name__ == "__main__":
    unittest.main()
