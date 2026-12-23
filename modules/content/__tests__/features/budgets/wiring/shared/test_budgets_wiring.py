"""Tests of wiring a temporary profile that loads the budgets of loads, a fixture module that hands skills and always-on text, and the agent module of a brand, on a temporary engine root and a temporary home: the loads over their limits are the listed issues, and the loads file lists every load."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_brand, wire_temporary_profile, wiring_file, write_json, write_text
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.modules.module_code import import_module_file
from lib.options.caps import HARD_CAP, cut_size
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "budgets" / "wiring" / "shared" / "bakery-notes"
BRAND = stock_brand()
# The key that the engine keys this module by: the one made from its folder's path.
MODULE_KEY = path_key(MODULE_FOLDER)
SOURCE = module_source(MODULE_FOLDER)
CUT_PERCENT = 30

# Settings under which the fixture's greeting, the description and body of `close-till`, and the body of `open-till` are over their limits, and `open-till` is exempt.
SETTINGS = {
    "load_limits": {"always_on_chars": 8000, "description_chars": 20, "body_chars": 40},
    "content_type_limits": {"notes": {"always_on_chars": 10}},
    "exempt_skills": ["open-till"],
}

# The size of a description over both its field's cap and the cap of its load, and the cap of its field.
DESCRIPTION_SIZE = 300
FIELD_CAP = 200

# VARIABLES ---------------------------------------------------------------- #

FIXTURE = import_module_file(FIXTURE_MODULE / "features" / "notes" / "wiring" / "shared" / "connectors.py")
LOADS_FILE_FORM = import_module_file(MODULE_FOLDER / "features" / "budgets" / "loads_file.py")
LIMITS = wiring_file(MODULE_FOLDER, "budgets", "shared", "limits")

# HELPERS ---------------------------------------------------------------- #


def over_message(part: str, content_type: str, path: str, size: int, limit: int) -> str:
    """Give the issue of one load over its limit, as the module writes it."""
    judged = {"part": part, "content_type": content_type, "path": path, "chars": size, "limit": limit, "hard_limit": None}
    return LIMITS.over_text(judged, module_source(FIXTURE_MODULE), CUT_PERCENT)


def path_of(loads: List[dict], content_type: str, part: str, name: str = "") -> str:
    """Find the file of the one load of a content-type and part whose path names the given text."""
    found = [load["path"] for load in loads if load["content_type"] == content_type and load["part"] == part and name in load["path"]]
    assert len(found) == 1, found
    return found[0]


def loads_file(wired_folder: Path) -> Path:
    """Give the loads file of a wired folder."""
    return wired_folder / read_places(wired_folder).wired_module_file(MODULE_KEY, LOADS_FILE_FORM.LOADS_FILE_NAME)


# CORE - TESTS ---------------------------------------------------------------- #


class BudgetsWiringTest(unittest.TestCase):
    def temporary_folder(self) -> Path:
        """Give a new temporary folder that is removed after the test."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return Path(os.path.realpath(temporary.name))

    def wire(self, settings: Dict, with_fixture: bool = True, cut_percent: int = CUT_PERCENT, field_limits: Optional[Dict] = None, extra: Sequence[Path] = (), skills: bool = False) -> WireProfileResult:
        """Wire the profile with the given settings of this module and the cut percentage, the agent module installing no plugin, the fixture module unless told otherwise, and any extra modules. The feature `skills` of this module is off unless asked for, since the fixture hands its own skills."""
        modules = [
            LoadedModule(Path("engine:baseline"), options={"caps": {"cut_percent": cut_percent}}),
            LoadedModule(MODULE_FOLDER, options={"budgets": settings, "features": {"skills": skills}, **({"limits": field_limits} if field_limits else {})}),
            *([LoadedModule(FIXTURE_MODULE)] if with_fixture else []),
            *(LoadedModule(folder) for folder in extra),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(self.temporary_folder(), BRAND, modules).result

    def cap_warnings(self, cut_percent: int) -> List[str]:
        """Wire a skill whose description is over its field's cap and its load's cap, and give the messages of the issues that name it or the percentage."""
        module = self.temporary_folder() / "kitchen"
        write_json(module / "module.json", {"name": "kitchen"})
        write_text(module / "content" / "skills" / "knead" / "README.md", f"---\ndescription: {'a' * DESCRIPTION_SIZE}\n---\n\nKnead.\n")
        limits = {"skills": {"description_chars": FIELD_CAP}}
        result = self.wire(SETTINGS, with_fixture=False, cut_percent=cut_percent, field_limits=limits, extra=[module], skills=True)
        issues = result.issues.as_dicts()
        return [issue["message"] for issue in issues if "kitchen" in issue["source"] + issue["message"] or "caps.cut_percent" in issue["message"]]

    def test_the_cut_percentage_sets_the_size_to_cut_to_of_a_field_warning_and_a_budget_warning_alike(self) -> None:
        budget_cap = SETTINGS["load_limits"]["description_chars"]
        for percent in (CUT_PERCENT, CUT_PERCENT * 2):
            with self.subTest(percent=percent):
                field, budget = self.cap_warnings(percent)
                self.assertIn(f"at most {cut_size(FIELD_CAP, percent)} characters", field)
                self.assertIn(f"at most {cut_size(budget_cap, percent)} characters", budget)

    def test_an_unusable_cut_percentage_gives_one_issue_and_the_warnings_still_name_a_size(self) -> None:
        messages = self.cap_warnings(100)
        own = [message for message in messages if "caps.cut_percent" in message]
        self.assertEqual(len(own), 1)
        self.assertEqual(len([message for message in messages if "at most" in message]), 2)

    def test_the_loads_over_their_limits_are_the_listed_issues_and_the_loads_file_lists_every_load(self) -> None:
        result = self.wire(SETTINGS)
        data = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))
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
        self.assertEqual(data["always_on_totals"], [{"path": greeting_path, "chars": len(FIXTURE.GREETING["text"]), "limit": limits["always_on_chars"], "hard_limit": HARD_CAP, "over": False}])

    def test_a_wiring_with_no_load_to_judge_over_its_limit_still_writes_the_loads_file_with_the_loads_it_measured(self) -> None:
        result = self.wire(SETTINGS, with_fixture=False)
        data = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))
        self.assertIsNotNone(data)
        self.assertEqual(data["loads"], [])

    def test_a_body_cap_above_the_hard_cap_is_lowered_with_one_issue_and_the_always_on_cap_keeps_its_value(self) -> None:
        load_limits = {**SETTINGS["load_limits"], "body_chars": HARD_CAP + 2000}
        result = self.wire({**SETTINGS, "load_limits": load_limits})
        own = [issue["message"] for issue in result.issues.as_dicts() if issue["source"] == SOURCE and "budgets." in issue["message"]]
        self.assertEqual(len(own), 1)
        self.assertIn("budgets.load_limits.body_chars", own[0])
        [total] = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))["always_on_totals"]
        self.assertEqual(total["limit"], load_limits["always_on_chars"])

    def test_an_option_with_a_wrong_part_takes_its_whole_default_with_one_issue_and_the_rest_is_judged(self) -> None:
        settings = {**SETTINGS, "content_type_limits": {**SETTINGS["content_type_limits"], "skills": "wrong"}}
        result = self.wire(settings)
        own = [issue["message"] for issue in result.issues.as_dicts() if issue["source"] == SOURCE]
        self.assertIn("budgets.content_type_limits", own[0])
        self.assertIn("so its default applies", own[0])
        self.assertEqual(len(own), 3)
        self.assertTrue((loads_file(result.wired_folder)).exists())


if __name__ == "__main__":
    unittest.main()
