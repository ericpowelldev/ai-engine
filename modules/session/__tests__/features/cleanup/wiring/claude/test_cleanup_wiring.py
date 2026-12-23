"""Tests of the wiring of the feature `cleanup` for Claude: the hook that it hands while `values` is off, with days of the wrong form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile, wiring_file
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULE_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name
SETTINGS_FILE_NAME = "settings.json"

# VARIABLES ---------------------------------------------------------------- #

HOOK = wiring_file(MODULE_FOLDER, "values", BRAND, "session_start_hook")
CLEANUP_SETTINGS = import_module_file(MODULE_FOLDER / "features" / "cleanup" / "cleanup_settings.py")

# CORE - TESTS ---------------------------------------------------------------- #


class CleanupWiringTest(unittest.TestCase):
    def test_days_of_the_wrong_form_are_one_issue_and_the_handed_hook_has_the_default(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        group, option = CLEANUP_SETTINGS.OPTION_GROUP, CLEANUP_SETTINGS.UNUSED_DAYS
        options = {FEATURES_KEY: {feature: feature == HOOK.CLEANUP_FEATURE for feature in HOOK.FEATURES_IN_ORDER}, group: {option: 0}}
        modules = [LoadedModule(MODULE_FOLDER, options=options), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(Path(temporary.name).resolve(), BRAND, modules, profile_name="bakery")
        [issue] = wiring.result.issues.as_dicts()
        self.assertIn(f"{group}.{option}", issue["message"])
        wired = wiring.result.wired_folder
        default = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"][group][option]
        hook = HOOK.session_start_hook(str(wiring.engine), str(wired), str(MODULE_FOLDER), [HOOK.CLEANUP_FEATURE], default)
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        self.assertIn(hook, settings["hooks"][HOOK.SESSION_START_EVENT])


if __name__ == "__main__":
    unittest.main()
