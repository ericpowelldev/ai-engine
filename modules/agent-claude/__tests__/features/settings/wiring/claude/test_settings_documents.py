"""Tests of the settings documents: the reading of one, the filling of its envs, and a temporary profile wired with a fixture module that has one, with the settings in the written file, the option `model`, and the settings changed outside the wiring."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, wiring_file, write_json, write_text
from baseline.features.placeholders.placeholders import NO_VALUE_TEXT
from baseline.features.wiring.session_context import SessionEnvs
from baseline.features.wiring.wire_profile import WireProfileResult

from .....wiring_test_kit import BRAND, MODULE_FOLDER, brand_fixtures_folder

# CONSTANTS ---------------------------------------------------------------- #

FIXTURE_MODULE = brand_fixtures_folder("settings") / "bakery-tools"
DOCUMENT_PATH = f"content/settings/{BRAND}.json"
SETTINGS_FILE_NAME = "settings.json"

# VARIABLES ---------------------------------------------------------------- #

DOCUMENTS = wiring_file(MODULE_FOLDER, "settings", BRAND, "settings_documents")

# CORE - DOCUMENT TESTS ---------------------------------------------------------------- #


class ReadSettingsDocumentTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "settings.json"

    def read(self, document: object):
        """Write a document and read it back."""
        self.path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
        return DOCUMENTS.read_settings_document(self.path)

    def test_a_missing_or_empty_document_has_no_group_and_no_problem(self) -> None:
        missing = DOCUMENTS.read_settings_document(self.path)
        for found in (missing, self.read({})):
            self.assertEqual((found.enforce, found.ignore, found.problems), ([], [], []))

    def test_a_group_with_a_problem_is_left_out_and_the_others_stay(self) -> None:
        document = {
            "enforce": [
                {"why": "Good.", "settings": {"a": 1}},
                "plain text",
                {"why": "", "settings": {}},
                {"why": "No settings.", "settings": []},
                {"why": "Replace.", "settings": {}, "replace": "a.b"},
                {"why": "Replace.", "settings": {}, "replace": ["a..b"]},
            ],
            "ignore": [
                {"why": "Good.", "patterns": ["x"]},
                {"why": "No patterns.", "patterns": []},
                {"why": "Items.", "patterns": ["x", ""]},
                {"patterns": ["x"]},
            ],
        }
        found = self.read(document)
        self.assertEqual(([group["why"] for group in found.enforce], [group["why"] for group in found.ignore]), (["Good."], ["Good."]))
        self.assertEqual([problem.partition(":")[0] for problem in found.problems], [*(f"enforce group at position {place}" for place in range(2, 7)), *(f"ignore group at position {place}" for place in range(2, 5))])

    def test_groups_that_are_no_list_and_a_file_that_is_no_object_are_problems(self) -> None:
        self.assertEqual(self.read({"enforce": {}, "ignore": "x"}).problems, ["enforce must be a list", "ignore must be a list"])
        for text in ("{", "[]"):
            with self.subTest(text=text):
                found = self.read(text)
                self.assertEqual((found.enforce, len(found.problems)), ([], 1))

    def test_each_env_is_filled_at_any_depth_and_a_secret_stays_while_a_missing_one_says_so_each_with_a_problem(self) -> None:
        envs = SessionEnvs({"OVEN": "/oven", "KEY": "hidden"}, frozenset({"KEY"}))
        problems: list = []
        filled = DOCUMENTS.fill_envs({"{{ENV:OVEN}}": ["{{ENV:OVEN}}/a", {"b": "{{ENV:KEY}} {{ENV:NONE}}"}, 3]}, envs, problems)
        self.assertEqual(filled, {"/oven": ["/oven/a", {"b": f"{{{{ENV:KEY}}}} {NO_VALUE_TEXT}"}, 3]})
        self.assertEqual(len(problems), 2)
        self.assertNotIn("hidden", " ".join(problems))


# CORE - WIRING TESTS ---------------------------------------------------------------- #


class SettingsWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, extra_module: Optional[Path] = None, options: Optional[dict] = None) -> WireProfileResult:
        """Wire a profile that loads the fixture module, any extra module, and this module with the options."""
        folders = [FIXTURE_MODULE, *([extra_module] if extra_module else [])]
        return wire_temporary_profile(self.root, BRAND, [*map(LoadedModule, folders), LoadedModule(MODULE_FOLDER, options)], profile_name="bakery").result

    def read_settings(self, result: WireProfileResult) -> dict:
        """Read the written settings file."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def test_the_documents_groups_are_in_the_written_settings(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.read_settings(result)
        self.assertIn("Read(/recipes/**)", settings["permissions"]["allow"])
        self.assertEqual(settings["permissions"]["deny"], ["WebFetch"])

    def test_a_set_model_is_written_as_the_model_key_and_an_absent_one_leaves_it_out(self) -> None:
        self.assertNotIn("model", self.read_settings(self.wire()))
        result = self.wire(options={"settings": {"model": "fast"}})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(self.read_settings(result)["model"], "fast")

    def test_a_model_that_is_no_name_is_an_issue_and_leaves_the_key_out(self) -> None:
        result = self.wire(options={"settings": {"model": 7}})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        self.assertNotIn("model", self.read_settings(result))

    def test_a_setting_changed_outside_is_one_issue_and_undone_and_an_ignored_one_is_none_and_stays(self) -> None:
        first = self.wire()
        changed = self.read_settings(first)
        changed["permissions"]["allow"].append("Bash(rm *)")
        changed["feedbackSurveyState"] = {"seen": 1}
        (first.wired_folder / SETTINGS_FILE_NAME).write_text(json.dumps(changed), encoding="utf-8")
        second = self.wire()
        extra = second.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertIn("permissions.allow", extra[0]["message"])
        self.assertIn("Bash(rm *)", extra[0]["message"])
        rewritten = self.read_settings(second)
        self.assertNotIn("Bash(rm *)", rewritten["permissions"]["allow"])
        self.assertEqual(rewritten["feedbackSurveyState"], {"seen": 1})
        third = self.wire()
        self.assertEqual(third.issues.as_dicts(), [])
        self.assertEqual(self.read_settings(third), rewritten)

    def test_an_unchanged_or_removed_settings_file_is_compared(self) -> None:
        first = self.wire()
        unchanged = self.wire()
        self.assertEqual(unchanged.issues.as_dicts(), [])
        (first.wired_folder / SETTINGS_FILE_NAME).unlink()
        removed = self.wire()
        extra = removed.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertIn(SETTINGS_FILE_NAME, extra[0]["message"])
        self.assertTrue((removed.wired_folder / SETTINGS_FILE_NAME).is_file())

    def test_a_group_with_a_problem_is_an_issue_that_names_its_document_and_the_others_are_handed(self) -> None:
        extra_module = self.root / "modules" / "oven-tools"
        write_json(extra_module / "module.json", {"name": "oven-tools"})
        write_json(extra_module / DOCUMENT_PATH, {"enforce": [{"settings": {"model": "fast"}}, {"why": "Warm ovens.", "settings": {"env": {"OVEN": "on"}}}]})
        result = self.wire(extra_module)
        extra = result.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertIn("oven-tools", extra[0]["source"])
        self.assertIn("why", extra[0]["message"])
        settings = self.read_settings(result)
        self.assertEqual(settings["env"], {"OVEN": "on"})
        self.assertNotIn("model", settings)

    # Precedence Over Modules //

    def wire_over_hooks(self, document: Optional[dict] = None, options: Optional[dict] = None) -> dict:
        """Wire a module that hands a hook in the read phase, with a script in a feature, and the module of the architect with the document, loaded before it. Give the written settings."""
        hooking = self.root / "modules" / "timer-tools"
        write_json(hooking / "module.json", {"name": "timer-tools", "features": {"timer": True}})
        write_text(hooking / "features" / "timer" / "scripts" / "ring.py", "")
        handing = "def hand(context):\n    context.handoffs.hand('claude_settings', {'settings': {'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'ring'}]}]}}})\n\n\nREAD = [hand]\n"
        write_text(hooking / "features" / "timer" / "wiring" / BRAND / "connectors.py", handing)
        own = self.root / "modules" / "own-tools"
        write_json(own / "module.json", {"name": "own-tools"})
        if document is not None:
            write_json(own / DOCUMENT_PATH, {"enforce": [{"why": "Own choice.", **document}]})
        folders = [LoadedModule(own), LoadedModule(hooking), LoadedModule(MODULE_FOLDER, options)]
        return self.read_settings(wire_temporary_profile(self.root, BRAND, folders, profile_name="bakery").result)

    def test_a_replace_removes_a_hook_that_a_module_hands_after_the_hand_phase(self) -> None:
        self.assertEqual(self.wire_over_hooks({"settings": {"hooks": {"Stop": []}}, "replace": ["hooks.Stop"]})["hooks"]["Stop"], [])

    def test_a_replace_sets_the_allow_rules_whole(self) -> None:
        settings = self.wire_over_hooks({"settings": {"permissions": {"allow": ["Read(/flour/**)"]}}, "replace": ["permissions.allow"]})
        self.assertEqual(settings["permissions"]["allow"], ["Read(/flour/**)"])

    def test_a_document_without_replace_keeps_every_hook_and_rule_and_adds_its_own(self) -> None:
        plain = self.wire_over_hooks()
        document = {"settings": {"hooks": {"Stop": []}, "permissions": {"allow": ["Read(/flour/**)"]}}}
        settings = self.wire_over_hooks(document)
        self.assertEqual(settings["hooks"], plain["hooks"])
        self.assertEqual(settings["permissions"]["allow"], [*plain["permissions"]["allow"], "Read(/flour/**)"])

    def test_the_option_model_wins_over_a_document(self) -> None:
        self.assertEqual(self.wire_over_hooks({"settings": {"model": "slow"}}, options={"settings": {"model": "fast"}})["model"], "fast")


if __name__ == "__main__":
    unittest.main()
