"""Tests of wiring a temporary profile that loads content-type-settings, a fixture module with a settings document for Claude, and the agent module of the brand Claude, on a temporary engine root and a temporary home: the settings in the written file, the problems of a document, and the settings changed outside the wiring."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, agent_module_folder, wire_temporary_profile, write_json
from baseline.connectors.wire_profile import WireProfileResult
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "bakery-tools"
SETTINGS_FILE_NAME = "settings.json"
COPY_FILE = Path(path_key(MODULE_FOLDER)) / "written-settings.json"

# The connectors file of a module that hands two values the settings file leaves out: one with a key that no settings entry has, and one whose `replace` holds an empty path.
LEFT_OUT_ENTRIES_CONNECTORS = (
    "def hand_left_out_entries(context):\n"
    "    context.handoffs.hand('claude_settings', {'settings': {'model': 'fast'}, 'why': 'Warm ovens.'})\n"
    "    context.handoffs.hand('claude_settings', {'settings': {'env': {'OVEN': 'on'}}, 'replace': ['']})\n"
    "HAND = [hand_left_out_entries]\n"
)
# The issue of a wiring that compares the settings file: the claim of the file, which no module of the run reads.
CLAIM_ISSUE = {"source": "handoff outside_changes_claim", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}

# CORE - TESTS ---------------------------------------------------------------- #


class SettingsWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, extra_module: Optional[Path] = None) -> WireProfileResult:
        """Wire the profile that loads this module, the fixture module, any extra module, and the agent module, the agent module installing no plugin."""
        folders = [MODULE_FOLDER, FIXTURE_MODULE, *([extra_module] if extra_module else [])]
        modules = [*(LoadedModule(folder) for folder in folders), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(self.root, BRAND, modules, profile_name="bakery").result

    def read_settings(self, result: WireProfileResult) -> dict:
        """Read the written settings file."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def test_the_documents_groups_are_in_the_written_settings_and_the_copy_equals_them(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.read_settings(result)
        self.assertIn("Read(/recipes/**)", settings["permissions"]["allow"])
        self.assertEqual(settings["permissions"]["deny"], ["WebFetch"])
        self.assertEqual(json.loads((result.wired_folder / COPY_FILE).read_text(encoding="utf-8")), settings)

    def test_a_setting_changed_outside_is_one_issue_an_ignored_one_none_and_the_file_is_written_again(self) -> None:
        first = self.wire()
        changed = self.read_settings(first)
        changed["permissions"]["allow"].append("Bash(rm *)")
        changed["feedbackSurveyState"] = {"seen": 1}
        (first.wired_folder / SETTINGS_FILE_NAME).write_text(json.dumps(changed), encoding="utf-8")
        second = self.wire()
        extra = [issue for issue in second.issues.as_dicts() if issue != CLAIM_ISSUE]
        self.assertEqual(len(second.issues.as_dicts()), 2)
        self.assertIn(CLAIM_ISSUE, second.issues.as_dicts())
        self.assertEqual(len(extra), 1)
        self.assertIn("permissions.allow", extra[0]["message"])
        self.assertIn("Bash(rm *)", extra[0]["message"])
        rewritten = self.read_settings(second)
        self.assertEqual(rewritten, json.loads((second.wired_folder / COPY_FILE).read_text(encoding="utf-8")))
        self.assertNotIn("Bash(rm *)", rewritten["permissions"]["allow"])
        self.assertNotIn("feedbackSurveyState", rewritten)

    def test_an_unchanged_or_removed_settings_file_is_compared(self) -> None:
        first = self.wire()
        unchanged = self.wire()
        self.assertEqual(unchanged.issues.as_dicts(), [CLAIM_ISSUE])
        (first.wired_folder / SETTINGS_FILE_NAME).unlink()
        removed = self.wire()
        extra = [issue for issue in removed.issues.as_dicts() if issue != CLAIM_ISSUE]
        self.assertEqual(len(extra), 1)
        self.assertIn("removed", extra[0]["message"])
        self.assertTrue((removed.wired_folder / SETTINGS_FILE_NAME).is_file())

    def test_a_group_with_a_problem_is_an_issue_that_names_its_document_and_the_others_are_handed(self) -> None:
        extra_module = self.root / "modules" / "oven-tools"
        write_json(extra_module / "module.json", {"name": "oven-tools", "engine_version": json.loads((ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME).read_text(encoding="utf-8"))["version"]})
        write_json(extra_module / "wiring" / BRAND / SETTINGS_FILE_NAME, {"enforce": [{"settings": {"model": "fast"}}, {"why": "Warm ovens.", "settings": {"env": {"OVEN": "on"}}}]})
        result = self.wire(extra_module)
        extra = result.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertIn("oven-tools", extra[0]["source"])
        self.assertIn("why", extra[0]["message"])
        settings = self.read_settings(result)
        self.assertEqual(settings["env"], {"OVEN": "on"})
        self.assertNotIn("model", settings)

    def test_a_handed_entry_that_the_settings_file_leaves_out_is_left_out_of_the_copy(self) -> None:
        extra_module = self.root / "modules" / "oven-tools"
        write_json(extra_module / "module.json", {"name": "oven-tools", "engine_version": json.loads((ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME).read_text(encoding="utf-8"))["version"]})
        connectors = extra_module / "wiring" / BRAND / "connectors.py"
        connectors.parent.mkdir(parents=True)
        connectors.write_text(LEFT_OUT_ENTRIES_CONNECTORS, encoding="utf-8")
        result = self.wire(extra_module)
        settings = self.read_settings(result)
        self.assertNotIn("model", settings)
        self.assertNotIn("OVEN", settings.get("env", {}))
        self.assertEqual(json.loads((result.wired_folder / COPY_FILE).read_text(encoding="utf-8")), settings)


if __name__ == "__main__":
    unittest.main()
