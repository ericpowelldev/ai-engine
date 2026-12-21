"""Tests of wiring a temporary profile that loads settings-documents, a fixture module with an agent settings document for Claude, and the agent module of the brand Claude, on a temporary engine root and a temporary home: the settings in the written file, the problems of a document, and the settings changed outside the wiring."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, agent_module_folder, wire_temporary_profile, wiring_file, write_json
from baseline.connectors.wire_profile import WireProfileResult
from baseline.file_names import ENGINE_VERSION_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "bakery-tools"
SETTINGS_FILE_NAME = "settings.json"
COPY_FILE = Path("written-settings.json")

# The connectors file of a module that hands two values the settings file leaves out: one with a key that no settings entry has, and one whose `replace` holds an empty path.
LEFT_OUT_ENTRIES_CONNECTORS = (
    "def hand_left_out_entries(context):\n"
    "    context.handoffs.hand('claude_settings', {'settings': {'model': 'fast'}, 'why': 'Warm ovens.'})\n"
    "    context.handoffs.hand('claude_settings', {'settings': {'env': {'OVEN': 'on'}}, 'replace': ['']})\n"
    "HAND = [hand_left_out_entries]\n"
)
# CORE - TESTS ---------------------------------------------------------------- #


class SettingsWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, extra_module: Optional[Path] = None, options: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile that loads this module with the options, the fixture module, any extra module, and the agent module, the agent module installing no plugin."""
        folders = [FIXTURE_MODULE, *([extra_module] if extra_module else [])]
        modules = [LoadedModule(MODULE_FOLDER, options), *(LoadedModule(folder) for folder in folders), LoadedModule(agent_module_folder(BRAND))]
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

    def test_the_model_entry_exists_only_for_a_set_model(self) -> None:
        settings_documents = wiring_file(MODULE_FOLDER, BRAND, "settings_documents")
        self.assertIsNone(settings_documents.model_entry(None))
        self.assertEqual(settings_documents.model_entry("fast"), {"settings": {"model": "fast"}})

    def test_a_set_model_is_written_as_the_model_key_and_an_absent_one_leaves_it_out(self) -> None:
        self.assertNotIn("model", self.read_settings(self.wire()))
        result = self.wire(options={"model": "fast"})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(self.read_settings(result)["model"], "fast")

    def test_a_model_that_is_no_name_is_an_issue_and_leaves_the_key_out(self) -> None:
        result = self.wire(options={"model": 7})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        self.assertNotIn("model", self.read_settings(result))

    def test_a_setting_changed_outside_is_one_issue_an_ignored_one_none_and_the_file_is_written_again(self) -> None:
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
        self.assertEqual(rewritten, json.loads((second.wired_folder / COPY_FILE).read_text(encoding="utf-8")))
        self.assertNotIn("Bash(rm *)", rewritten["permissions"]["allow"])
        self.assertNotIn("feedbackSurveyState", rewritten)

    def test_an_unchanged_or_removed_settings_file_is_compared(self) -> None:
        first = self.wire()
        unchanged = self.wire()
        self.assertEqual(unchanged.issues.as_dicts(), [])
        (first.wired_folder / SETTINGS_FILE_NAME).unlink()
        removed = self.wire()
        extra = removed.issues.as_dicts()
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

    def test_a_handed_entry_that_the_settings_file_leaves_out_is_left_out_of_the_file_and_its_copy(self) -> None:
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
