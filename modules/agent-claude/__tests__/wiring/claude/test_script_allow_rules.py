"""Test of the allow rules of scripts: every declared script of every loaded module is allowed alone and with arguments, in both forms of its line, and nothing else is."""

# IMPORTS ---------------------------------------------------------------- #

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.runs.runs import double_quoted_run_line, run_line

from .wiring_test_kit import BRAND, MODULE_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = "/my engine"
WIRED_FOLDER = "/my wired"

# CORE - TESTS ---------------------------------------------------------------- #


class ScriptAllowRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rules_file = wiring_file(MODULE_FOLDER, BRAND, "script_allow_rules")

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def module(self, name: str, text: str) -> str:
        """Write a module folder with the given text as its `module.json` and give its path."""
        folder = self.root / name
        folder.mkdir()
        (folder / "module.json").write_text(text, encoding="utf-8")
        return str(folder)

    def hand(self, folders: list) -> list:
        """Run the connector for the given module folders and give what it handed."""
        handed = []
        context = SimpleNamespace(
            places=SimpleNamespace(engine_root=ENGINE_ROOT, profile_folder="/my profile", project_profile_folder=None, state_folder="/my state", module_data_folder="/my data"),
            writer=SimpleNamespace(wired_folder=WIRED_FOLDER),
            modules=[SimpleNamespace(folder=folder) for folder in folders],
            handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))),
        )
        self.rules_file.hand_script_allow_rules(context)
        return handed

    def test_each_declared_script_is_allowed_alone_and_with_arguments_in_both_forms_of_its_line(self) -> None:
        first = self.module("first folder", json.dumps({"scripts": {"bake": "a.py", "stir": "b.py"}}))
        second = self.module("second", json.dumps({"scripts": {"serve": "c.py"}}))
        handed = self.hand([first, second])
        self.assertEqual([name for name, _value in handed], [self.rules_file.SETTINGS_HANDOFF])
        allowed = handed[0][1]["settings"]["permissions"]["allow"]
        for folder, script in ((first, "bake"), (first, "stir"), (second, "serve")):
            for line in (run_line(ENGINE_ROOT, WIRED_FOLDER, folder, script), double_quoted_run_line(ENGINE_ROOT, WIRED_FOLDER, folder, script)):
                self.assertIn(f"Bash({line})", allowed)
                self.assertIn(f"Bash({line} *)", allowed)
        self.assertEqual(len(allowed), len(set(allowed)))

    def test_a_module_that_declares_no_script_or_has_no_readable_file_adds_no_script_rule(self) -> None:
        folders = [self.module("none", json.dumps({"name": "none"})), self.module("broken", "not json"), str(self.root / "missing"), self.module("odd", json.dumps({"scripts": ["a"]}))]
        allowed = self.hand(folders)[0][1]["settings"]["permissions"]["allow"]
        self.assertFalse([rule for rule in allowed if rule.startswith("Bash(")])

    def test_the_places_of_the_engine_are_readable_and_only_the_data_folder_of_the_modules_is_writable(self) -> None:
        folder = self.module("m", json.dumps({}))
        allowed = self.hand([folder])[0][1]["settings"]["permissions"]["allow"]
        for place in (ENGINE_ROOT, WIRED_FOLDER, "/my profile", "/my state", "/my data", folder):
            self.assertIn(f"Read(/{place}/**)", allowed)
        self.assertEqual([rule for rule in allowed if rule.startswith("Edit(")], ["Edit(//my data/**)"])
        self.assertFalse([rule for rule in allowed if "None" in rule])


if __name__ == "__main__":
    unittest.main()
