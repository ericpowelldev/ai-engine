"""Tests of wiring a temporary profile that loads the budgets of loads, a fixture module that hands skills and always-on text, and the agent module of a brand, on a temporary engine root and a temporary home: the loads over their limits are the listed issues, and the loads file lists every load."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_brand, stock_limits, wire_temporary_profile, wiring_file, write_json
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.modules.module_code import import_module_file
from lib.options.caps import cut_size
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "budgets" / "wiring" / "shared" / "bakery-notes"
BRAND = stock_brand()
# The key that the engine keys this module by: the one made from its folder's path.
MODULE_KEY = path_key(MODULE_FOLDER)
SOURCE = module_source(MODULE_FOLDER)
CUT_PERCENT = 30
HARD_CAP = stock_limits()["general"]["hard_cap"]

# Limits under which the fixture's greeting, the description and body of `close-till`, and the body of `open-till` are over, and `open-till` is exempt.
LIMITS_GIVEN = {
    "general": {"always_on_total": 8000, "description": 20, "body": 40, "exempt_skills": ["open-till"]},
    "instructions": {"always_on": 10},
}

# The size of an always-on statement over both its own cap and the cap of the always-on total, and those two caps.
STATEMENT_SIZE = 300
STATEMENT_CAP = 200
TOTAL_CAP = 250

# VARIABLES ---------------------------------------------------------------- #

FIXTURE = import_module_file(FIXTURE_MODULE / "features" / "notes" / "wiring" / "shared" / "connectors.py")
LOADS_FILE_FORM = import_module_file(MODULE_FOLDER / "features" / "budgets" / "loads_file.py")
BUDGET_LIMITS = wiring_file(MODULE_FOLDER, "budgets", "shared", "limits")

# HELPERS ---------------------------------------------------------------- #


def over_message(part: str, content_type: str, path: str, size: int, limit: int) -> str:
    """Give the issue of one load over its limit, as the module writes it."""
    judged = {"part": part, "content_type": content_type, "path": path, "chars": size, "limit": limit, "amended_limit": limit, "hard_limit": None}
    return BUDGET_LIMITS.over_text(judged, module_source(FIXTURE_MODULE), CUT_PERCENT)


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

    def wire(self, changes: Optional[Dict] = None, with_fixture: bool = True, cut_percent: int = CUT_PERCENT, extra: Sequence[Path] = ()) -> WireProfileResult:
        """Wire the profile with the limits given, changed value by value, and the cut percentage, the agent module installing no plugin, the fixture module unless told otherwise, and any extra modules. The feature `skills` of this module is off, since the fixture hands its own skills."""
        modules = [
            LoadedModule(MODULE_FOLDER, options={"features": {"skills": False}}),
            *([LoadedModule(FIXTURE_MODULE)] if with_fixture else []),
            *(LoadedModule(folder) for folder in extra),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        changes = changes or {}
        limits = {group: {**LIMITS_GIVEN.get(group, {}), **changes.get(group, {})} for group in {*LIMITS_GIVEN, *changes}}
        limits["general"]["cut_percent"] = cut_percent
        return wire_temporary_profile(self.temporary_folder(), BRAND, modules, limits=limits).result

    def cap_warnings(self, cut_percent: int) -> List[str]:
        """Wire an always-on rule whose statement is over its own cap and the cap of the always-on total, and give the messages of the issues of a size or of the percentage."""
        module = self.temporary_folder() / "kitchen"
        write_json(module / "module.json", {"name": "kitchen"})
        rule = {"name": "global-knead", "statement": "a" * STATEMENT_SIZE}
        write_json(module / "content" / "activities" / "global.json", {"name": "global", "always_on": True, "rules": [rule], "gotchas": []})
        changes = {"general": {"always_on_total": TOTAL_CAP}, "activities": {"rule": {"statement": STATEMENT_CAP}}}
        issues = self.wire(changes, with_fixture=False, cut_percent=cut_percent, extra=[module]).issues.as_dicts()
        return [issue["message"] for issue in issues if "soft cap" in issue["message"] or "general.cut_percent" in issue["message"]]

    def test_the_cut_percentage_sets_the_size_to_cut_to_of_a_field_warning_and_a_budget_warning_alike(self) -> None:
        for percent in (CUT_PERCENT, CUT_PERCENT * 2):
            with self.subTest(percent=percent):
                field, budget = self.cap_warnings(percent)
                self.assertIn(f"at most {cut_size(STATEMENT_CAP, percent)} characters", field)
                self.assertIn(f"at most {cut_size(TOTAL_CAP, percent)} characters", budget)

    def test_an_unusable_cut_percentage_gives_one_issue_and_the_warnings_still_name_a_size(self) -> None:
        messages = self.cap_warnings(100)
        own = [message for message in messages if "general.cut_percent" in message]
        self.assertEqual(len(own), 1)
        self.assertEqual(len([message for message in messages if "at most" in message]), 2)

    def test_the_loads_over_their_limits_are_the_listed_issues_and_the_loads_file_lists_every_load(self) -> None:
        result = self.wire()
        data = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))
        loads = data["loads"]
        greeting_path = path_of(loads, "instructions", "always_on")
        close_description_path = path_of(loads, "skills", "description", FIXTURE.CLOSE_TILL["name"])
        close_body_path = path_of(loads, "skills", "body", FIXTURE.CLOSE_TILL["name"])
        limits = LIMITS_GIVEN["general"]
        expected = [
            over_message("always_on", "instructions", greeting_path, len(FIXTURE.GREETING["text"]), LIMITS_GIVEN["instructions"]["always_on"]),
            over_message("description", "skills", close_description_path, len(FIXTURE.CLOSE_TILL["description"]), limits["description"]),
            over_message("body", "skills", close_body_path, len(FIXTURE.CLOSE_TILL["body"]), limits["body"]),
        ]
        self.assertEqual(result.issues.as_dicts(), [{"source": SOURCE, "message": message} for message in expected])
        self.assertTrue(all(path_key(FIXTURE_MODULE) not in issue["message"] for issue in result.issues.as_dicts()))
        self.assertTrue(all(load["module_folder"] and "module_label" in load for load in loads))
        exempt_body = [load for load in loads if load["exempt"]]
        self.assertEqual([load["path"] for load in exempt_body], [path_of(loads, "skills", "body", FIXTURE.OPEN_TILL["name"])])
        self.assertFalse(exempt_body[0]["over"])
        self.assertEqual(data["always_on_totals"], [{"path": greeting_path, "chars": len(FIXTURE.GREETING["text"]), "limit": limits["always_on_total"], "amended_limit": limits["always_on_total"], "hard_limit": HARD_CAP, "over": False}])

    def test_a_wiring_with_no_load_to_judge_over_its_limit_still_writes_the_loads_file_with_the_loads_it_measured(self) -> None:
        result = self.wire(with_fixture=False)
        data = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))
        self.assertIsNotNone(data)
        self.assertEqual(data["loads"], [])
        self.assertEqual(data["chars_per_token"], stock_limits()["general"]["chars_per_token"])

    def test_an_unusable_number_of_characters_per_token_is_one_issue_and_the_engines_own_applies(self) -> None:
        result = self.wire({"general": {"chars_per_token": 0}}, with_fixture=False)
        [message] = [issue["message"] for issue in result.issues.as_dicts() if "general.chars_per_token" in issue["message"]]
        self.assertIn("engine's own value applies", message)
        data = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))
        self.assertEqual(data["chars_per_token"], stock_limits()["general"]["chars_per_token"])

    def test_a_body_cap_above_the_hard_cap_is_lowered_with_one_issue_and_the_always_on_cap_keeps_its_value(self) -> None:
        result = self.wire({"general": {"body": HARD_CAP + 2000}})
        own = [issue["message"] for issue in result.issues.as_dicts() if issue["source"] == SOURCE and "general." in issue["message"]]
        self.assertEqual(len(own), 1)
        self.assertIn("general.body", own[0])
        [total] = LOADS_FILE_FORM.read_loads(loads_file(result.wired_folder))["always_on_totals"]
        self.assertEqual(total["limit"], LIMITS_GIVEN["general"]["always_on_total"])


if __name__ == "__main__":
    unittest.main()
