"""Tests of the settings file of Claude: the handed settings entries merged in order and written once, the lists that an entry replaces, the hooks that a later entry removes, the values that are no entries, and the written settings handed on."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.connectors.session_context import Handoffs
from baseline.connectors.wiring_load import PHASE_LAST
from baseline.issues.issues import Issues
from baseline.wired_folder.writer import Writer

from .wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# HELPERS ---------------------------------------------------------------- #


def hook(command: str) -> dict:
    """Build one hook entry that runs a command."""
    return {"hooks": [{"type": "command", "command": command}]}


# CORE - SETTINGS FILE TESTS ---------------------------------------------------------------- #


class SettingsFileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, BRAND, "settings_file")
        cls.merge = importlib.import_module(f"{cls.files.__package__}.settings_merge")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)
        self.handoffs = Handoffs()

    def hand(self, module: str, settings: object, replace: object = None) -> None:
        """Hand a settings entry for a module, with `replace` when given."""
        value = {self.files.SETTINGS_KEY: settings} if replace is None else {self.files.SETTINGS_KEY: settings, self.files.REPLACE_KEY: replace}
        self.handoffs.hand(self.files.SETTINGS_HANDOFF, value, module)

    def run_connector(self) -> None:
        """Run the last connector in a last-phase context, then finish the writer."""
        self.files.write_settings_file(connector_context(self.root, "write_settings_file", PHASE_LAST, self.writer, self.issues, handoffs=self.handoffs))
        self.writer.finish(self.issues)

    def written(self) -> dict:
        """Read the written settings file."""
        return json.loads((self.wired / self.files.SETTINGS_FILE).read_text(encoding="utf-8"))

    def test_entries_merge_in_order_and_the_written_settings_are_handed(self) -> None:
        self.hand("kitchen", {"model": "small", "permissions": {"allow": ["Read", "Edit"], "deny": ["Write"]}})
        self.hand("shop", {"model": "large", "permissions": {"allow": ["Edit", "Grep", "Grep"]}, "env": {"REGION": "south"}})
        self.run_connector()
        self.assertEqual(self.issues.as_dicts(), [])
        expected = {"model": "large", "permissions": {"allow": ["Read", "Edit", "Grep"], "deny": ["Write"]}, "env": {"REGION": "south"}}
        self.assertEqual(self.written(), expected)
        self.assertEqual(self.handoffs.get(self.files.SETTINGS_WRITTEN_HANDOFF), [{"path": self.files.SETTINGS_FILE, "settings": expected}])

    def test_replace_sets_a_named_list_whole_and_a_path_to_no_list_is_an_issue(self) -> None:
        self.hand("kitchen", {"permissions": {"allow": ["Read", "Edit"]}, "model": "small"})
        self.hand("shop", {"permissions": {"allow": ["Grep"]}}, ["permissions.allow", "model"])
        self.run_connector()
        self.assertEqual(self.written(), {"permissions": {"allow": ["Grep"]}, "model": "small"})
        self.assertEqual(len(self.issues), 1)
        self.assertIn("model", next(iter(self.issues)).message)

    def test_a_hook_that_a_later_entry_removes_or_turns_off_is_an_issue_of_that_entry(self) -> None:
        self.hand("kitchen", {"hooks": {"Stop": [hook("ring-bell")]}})
        self.hand("shop", {"hooks": {"Stop": [hook("lock-door")]}}, ["hooks.Stop"])
        self.hand("office", {self.merge.DISABLE_HOOKS_KEY: True})
        self.run_connector()
        self.assertEqual(self.written()["hooks"], {"Stop": [hook("lock-door")]})
        found = [(issue.source, issue.message) for issue in self.issues]
        self.assertEqual(len(found), 2)
        self.assertIn("ring-bell", found[0][1])
        self.assertTrue(found[0][0].startswith("module shop,") and found[0][0].endswith("entry 2"))
        self.assertTrue(found[1][0].startswith("module office,") and found[1][0].endswith("entry 3"))

    def test_a_hook_brought_and_kept_is_no_issue(self) -> None:
        self.hand("kitchen", {"hooks": {"Stop": [hook("ring-bell")]}})
        self.hand("shop", {"hooks": {"Stop": [hook("lock-door")]}})
        self.run_connector()
        self.assertEqual(self.issues.as_dicts(), [])
        self.assertEqual(self.written()["hooks"], {"Stop": [hook("ring-bell"), hook("lock-door")]})

    def test_values_that_are_no_entries_are_issues_and_left_out(self) -> None:
        self.handoffs.hand(self.files.SETTINGS_HANDOFF, ["not", "an", "object"], "kitchen")
        self.handoffs.hand(self.files.SETTINGS_HANDOFF, {"model": "small"}, "kitchen")
        self.handoffs.hand(self.files.SETTINGS_HANDOFF, {self.files.SETTINGS_KEY: {"model": "small"}, "why": "speed"}, "kitchen")
        self.hand("shop", {"model": "small"}, "permissions.allow")
        self.hand("shop", {"model": "large"})
        self.run_connector()
        self.assertEqual(len(self.issues), 4)
        self.assertEqual(self.written(), {"model": "large"})

    def test_no_entry_writes_no_file_and_hands_nothing(self) -> None:
        self.handoffs.hand(self.files.SETTINGS_HANDOFF, "not an entry", "kitchen")
        self.run_connector()
        self.assertFalse((self.wired / self.files.SETTINGS_FILE).exists())
        self.assertFalse((self.wired / self.files.SETTINGS_COPY_FILE).exists())
        self.assertEqual(self.handoffs.get(self.files.SETTINGS_WRITTEN_HANDOFF), [])

    def test_the_copy_holds_the_same_settings_as_the_settings_file(self) -> None:
        self.hand("kitchen", {"model": "small", "permissions": {"allow": ["Read"]}})
        self.run_connector()
        self.assertEqual((self.wired / self.files.SETTINGS_COPY_FILE).read_text(encoding="utf-8"), (self.wired / self.files.SETTINGS_FILE).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
