"""Tests of wiring a temporary profile that loads the budgets of loads, a fixture module that hands skills and always-on text, and the agent module of a brand, on a temporary engine root and a temporary home: the loads over their limits are the listed issues, and the loads file lists every load."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_brand, wire_temporary_profile, wiring_file
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.modules.module_code import import_module_file
from lib.names.names import path_key, path_words

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "budgets" / "wiring" / "shared" / "bakery-notes"
BRAND = stock_brand()
# The key that the engine keys this module by: the one made from its folder's path.
MODULE_KEY = path_key(MODULE_FOLDER)
WIRED_MODULE = f"engine/modules/{path_words(MODULE_FOLDER)}"
SOURCE = module_source(MODULE_FOLDER)

# Settings under which the fixture's greeting, the description and body of `close-till`, and the body of `open-till` are over their limits less the headroom, and `open-till` is exempt.
HEADROOM_PERCENT = 50
SETTINGS = {
    "load_limits": {"always_on_chars": 8000, "description_chars": 20, "body_chars": 40},
    "content_type_limits": {"notes": {"always_on_chars": 10}},
    "headroom_percent": HEADROOM_PERCENT,
    "exempt_skills": ["open-till"],
}

# VARIABLES ---------------------------------------------------------------- #

FIXTURE = import_module_file(FIXTURE_MODULE / "features" / "notes" / "wiring" / "shared" / "connectors.py")
LOADS_FILE_FORM = import_module_file(MODULE_FOLDER / "features" / "budgets" / "loads_file.py")
LOADS_FILE = f"{WIRED_MODULE}/{LOADS_FILE_FORM.LOADS_FILE_NAME}"
LIMITS = wiring_file(MODULE_FOLDER, "budgets", "shared", "limits")

# HELPERS ---------------------------------------------------------------- #


def over_message(part: str, content_type: str, path: str, size: int, limit: int) -> str:
    """Give the issue of one load over its limit less the headroom, as the module writes it."""
    judged = {"part": part, "content_type": content_type, "path": path, "chars": size, "limit": limit}
    return LIMITS.over_text(judged, HEADROOM_PERCENT, module_source(FIXTURE_MODULE))


def path_of(loads: List[dict], content_type: str, part: str, name: str = "") -> str:
    """Find the file of the one load of a content-type and part whose path names the given text."""
    found = [load["path"] for load in loads if load["content_type"] == content_type and load["part"] == part and name in load["path"]]
    assert len(found) == 1, found
    return found[0]


# CORE - TESTS ---------------------------------------------------------------- #


class BudgetsWiringTest(unittest.TestCase):
    def wire(self, settings: Dict, with_fixture: bool = True) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin, and the fixture module unless told otherwise."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, options={"budgets": settings}),
            *([LoadedModule(FIXTURE_MODULE)] if with_fixture else []),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules).result

    def test_the_loads_over_their_limits_are_the_listed_issues_and_the_loads_file_lists_every_load(self) -> None:
        result = self.wire(SETTINGS)
        data = LOADS_FILE_FORM.read_loads(result.wired_folder / LOADS_FILE)
        loads = data["loads"]
        greeting_path = path_of(loads, "notes", "always_on")
        close_description_path = path_of(loads, "skills", "description", FIXTURE.CLOSE_TILL["name"])
        close_body_path = path_of(loads, "skills", "body", FIXTURE.CLOSE_TILL["name"])
        limits = SETTINGS["load_limits"]
        expected = [
            over_message("always_on", "notes", greeting_path, len(FIXTURE.GREETING["text"]), SETTINGS["content_type_limits"]["notes"]["always_on_chars"]),
            over_message("description", "skills", close_description_path, len(FIXTURE.CLOSE_TILL["description"]), limits["description_chars"]),
            over_message("body", "skills", close_body_path, len(FIXTURE.CLOSE_TILL["body"]), limits["body_chars"]),
        ]
        self.assertEqual(result.issues.as_dicts(), [{"source": SOURCE, "message": message} for message in expected])
        self.assertTrue(all(path_key(FIXTURE_MODULE) not in issue["message"] for issue in result.issues.as_dicts()))
        self.assertTrue(all(load["module_folder"] and "module_label" in load for load in loads))
        exempt_body = [load for load in loads if load["exempt"]]
        self.assertEqual([load["path"] for load in exempt_body], [path_of(loads, "skills", "body", FIXTURE.OPEN_TILL["name"])])
        self.assertFalse(exempt_body[0]["over"])
        self.assertEqual(data["always_on_totals"], [{"path": greeting_path, "chars": len(FIXTURE.GREETING["text"]), "limit": limits["always_on_chars"], "over": False}])

    def test_a_wiring_with_no_load_to_judge_over_its_limit_still_writes_the_loads_file_with_the_loads_it_measured(self) -> None:
        result = self.wire(SETTINGS, with_fixture=False)
        data = LOADS_FILE_FORM.read_loads(result.wired_folder / LOADS_FILE)
        self.assertIsNotNone(data)
        self.assertEqual(data["loads"], [])

    def test_an_option_with_a_wrong_part_takes_its_whole_default_with_one_issue_and_the_rest_is_judged(self) -> None:
        settings = {**SETTINGS, "content_type_limits": {**SETTINGS["content_type_limits"], "skills": "wrong"}}
        result = self.wire(settings)
        own = [issue["message"] for issue in result.issues.as_dicts() if issue["source"] == SOURCE]
        self.assertIn("budgets.content_type_limits", own[0])
        self.assertIn("so its default applies", own[0])
        self.assertEqual(len(own), 3)
        self.assertTrue((result.wired_folder / LOADS_FILE).exists())


if __name__ == "__main__":
    unittest.main()
