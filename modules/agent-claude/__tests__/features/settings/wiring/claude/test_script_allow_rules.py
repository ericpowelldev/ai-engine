"""Tests of the allow rules of the engine's own places, and of the scripts that get none. The rules that scripts get are tested on a profile wired whole."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file, write_text

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# CORE - TESTS ---------------------------------------------------------------- #


class PlaceAllowRulesTest(unittest.TestCase):
    def test_the_places_of_the_engine_are_readable_and_only_the_data_folder_of_the_modules_is_writable(self) -> None:
        context = SimpleNamespace(
            places=SimpleNamespace(engine_root="/my engine", profile_folder="/my profile", project_profile_folder=None, state_folder="/my state", module_data_folder="/my data"),
            writer=SimpleNamespace(wired_folder="/my wired"),
            modules=[SimpleNamespace(folder="/a module")],
        )
        rules = wiring_file(MODULE_FOLDER, "settings", BRAND, "script_allow_rules").place_allow_rules(context)
        readable = ("my engine", "my wired", "my profile", "my state", "my data", "a module")
        self.assertEqual(rules, [*(f"Read(//{place}/**)" for place in readable), "Edit(//my data/**)"])


class ScriptAllowRulesTest(unittest.TestCase):
    def test_a_named_script_gets_no_rule_only_while_the_feature_whose_folder_holds_it_is_off(self) -> None:
        scripts = {"pull": "features/update/scripts/pull.py", "bake": "features/oven/scripts/bake.py", "weigh": "content/skills/weigh/scripts/weigh.py", "plain": "scripts/plain.py"}
        module = SimpleNamespace(scripts=scripts, features={"update": False, "oven": True})
        named = wiring_file(MODULE_FOLDER, "settings", BRAND, "script_allow_rules").named_scripts
        self.assertEqual(named(module), ["bake", "weigh", "plain"])
        module.features["update"] = True
        self.assertEqual(named(module), list(scripts))

    def test_a_script_of_a_check_gets_no_rule(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_text(root / "content/checks/tidy/scripts/check.py", "")
            write_text(root / "features/tidying/scripts/sweep.py", "")
            module = SimpleNamespace(key="tidy", folder=str(root), scripts={}, features={"tidying": True})
            context = SimpleNamespace(
                places=SimpleNamespace(engine_root="/my engine"),
                writer=SimpleNamespace(wired_folder="/my wired"),
                modules=[module],
                texts=SimpleNamespace(skills={}),
                handoffs={},
            )
            rules = "\n".join(wiring_file(MODULE_FOLDER, "settings", BRAND, "script_allow_rules").script_allow_rules(context))
            self.assertIn("sweep", rules)
            self.assertNotIn("check", rules)


if __name__ == "__main__":
    unittest.main()
