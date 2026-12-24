"""Tests of the option `skills.hidden`: a temporary profile wired with no name, with names, with a value of another kind, and with a settings document that states a skill of its own."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, wiring_file, write_json
from lib.forms.settings_document import DOCUMENT_PATH

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# VARIABLES ---------------------------------------------------------------- #

HIDDEN = wiring_file(MODULE_FOLDER, "skills", BRAND, "hidden_skills")

# CORE - HIDDEN SKILLS TESTS ---------------------------------------------------------------- #


class HiddenSkillsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, hidden: object, *modules: Path):
        """Wire a profile that states the option, and give the states of skills in the written settings, None when there are none, and the messages of the issues."""
        own = LoadedModule(MODULE_FOLDER, {HIDDEN.OPTION_GROUP: {HIDDEN.HIDDEN_OPTION: hidden}})
        wiring = wire_temporary_profile(self.root, BRAND, [*map(LoadedModule, modules), own])
        settings = json.loads((wiring.wired_folder / "settings.json").read_text(encoding="utf-8"))
        return settings.get(HIDDEN.OVERRIDES_KEY), [issue["message"] for issue in wiring.result.issues.as_dicts()]

    def test_each_name_is_hidden_from_the_agent_and_can_still_be_typed(self) -> None:
        self.assertEqual(self.wire(["bake", "account:ring"]), ({"bake": "user-invocable-only", "account:ring": "user-invocable-only"}, []))

    def test_an_empty_list_writes_nothing(self) -> None:
        self.assertEqual(self.wire([]), (None, []))

    def test_a_value_that_is_no_list_of_names_is_one_issue_that_names_the_option_and_writes_nothing(self) -> None:
        for hidden in ("bake", ["bake", 3]):
            with self.subTest(hidden=hidden):
                states, messages = self.wire(hidden)
                self.assertIsNone(states)
                self.assertEqual(len(messages), 1)
                self.assertIn(f"{HIDDEN.OPTION_GROUP}.{HIDDEN.HIDDEN_OPTION}", messages[0])

    def test_a_settings_document_wins_over_the_option(self) -> None:
        own = self.root / "modules" / "own-tools"
        write_json(own / "module.json", {"name": "own-tools"})
        write_json(own / DOCUMENT_PATH.format(brand=BRAND), {"enforce": [{"why": "Baking is done by the agent.", "settings": {HIDDEN.OVERRIDES_KEY: {"bake": "on"}}}]})
        self.assertEqual(self.wire(["bake", "ring"], own), ({"bake": "on", "ring": HIDDEN.HIDDEN_STATE}, []))


if __name__ == "__main__":
    unittest.main()
