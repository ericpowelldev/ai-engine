"""Tests of wiring a temporary profile that loads this module, a fixture module with activities, and the stock agent module of one brand, on a temporary engine root and a temporary home, with the part of the predicted activities run through the engine's entry script."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, files_under, wire_temporary_profile, wired_skill_text, wiring_file, write_text
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.content.entry import Entry
from baseline.file_names import MODULES_FOLDER_NAME
from lib.__tests__.environments import system_variables
from lib.forms.orientation_report_part import script_part_words
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "wiring" / "shared"
CONTENT_MODULE = FIXTURES / "seed-catalogue"
READER_MODULE = FIXTURES / "form-reader"
HANDED_FILE = "form-reader/handed.json"

# The stock agent module of a brand, and its brand, found by the module's name `agent-<brand>`.
AGENT_MODULE_FOLDER = sorted((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME).glob("agent-*"))[0]
BRAND = AGENT_MODULE_FOLDER.name[len("agent-") :]
TIMEOUT_SECONDS = 30
# The settings that leave the other features of the module off, so that the wired folder holds what the activities give.
ACTIVITIES_ONLY = {"features": {"budgets": False, "lookup": False, "on_demand": False}}

# HELPERS ---------------------------------------------------------------- #


def files_holding(folder: Path, text: str) -> List[str]:
    """List the files under a folder whose text holds the given text."""
    return [path for path in files_under(folder) if text in (folder / path).read_text(encoding="utf-8")]


# CORE - TESTS ---------------------------------------------------------------- #


class ActivitiesWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None, with_reader: bool = False) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the reader fixture loaded when asked, the agent module installing no plugin."""
        modules = [
            LoadedModule(MODULE_FOLDER, options={**ACTIVITIES_ONLY, **(settings or {})}),
            LoadedModule(CONTENT_MODULE),
            *([LoadedModule(READER_MODULE)] if with_reader else []),
            LoadedModule(AGENT_MODULE_FOLDER),
        ]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="seeds")
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def test_activities_become_skills_and_always_on_text_with_no_issue(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        cataloguing = files_holding(wired, "## cataloguing-label-packets")
        self.assertEqual(len(cataloguing), 1)
        skill_text = wired_skill_text(result, "activity-cataloguing")
        for expected in ("Load when cataloguing returned seeds.", "Why: An unlabelled packet cannot be lent again.", "- Do: Write the labels in pencil."):
            self.assertIn(expected, skill_text)
        self.assertEqual(len([path for path in files_holding(wired, "catalogue/**/*.csv") if path not in cataloguing]), 1)
        self.assertEqual(len(files_holding(wired, "## germination-count-trays")), 1)
        always_on = files_holding(wired, "## global-keep-it-short")
        self.assertEqual(len(always_on), 1)
        self.assertEqual(files_holding(wired, "global-report-changes"), [])
        patterns = json.loads((wired / read_places(wired).wired_module_file(path_key(MODULE_FOLDER), "activity-patterns.json")).read_text(encoding="utf-8"))
        self.assertEqual(patterns, {"patterns": {"activity-cataloguing": ["catalogue/**/*.csv"]}})

    def test_the_forms_for_other_modules_are_handed_and_the_predicted_activities_run_through_the_entry_script(self) -> None:
        result = self.wire(with_reader=True)
        self.assertEqual(result.issues.as_dicts(), [])
        handed = json.loads((result.wired_folder / HANDED_FILE).read_text(encoding="utf-8"))
        self.assertEqual([part["content_type"] for part in handed["worker_part"]], ["activities"])
        self.assertIn("## global-report-changes", handed["worker_part"][0]["text"])
        self.assertNotIn("global-keep-it-short", handed["worker_part"][0]["text"])
        [part] = handed["orientation_report_part"]
        folder = self.root / "seed-bank"
        for path in ("catalogue/beans.csv", "catalogue/old/peas.csv", "notes.md", ".archive/catalogue/x.csv"):
            write_text(folder / path, "x")
        environment = {**system_variables(), "HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        self.assertEqual(part["module_folder"], str(MODULE_FOLDER))
        words = script_part_words(self.engine, result.wired_folder, part)
        done = subprocess.run(words, cwd=folder, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(done.stdout.splitlines()[-1], "- activity-cataloguing: matches catalogue/beans.csv and 1 more")

    def test_an_option_place_that_is_no_whole_number_takes_its_default_with_an_issue(self) -> None:
        result = self.wire({"place": {"activities": "first", "instructions": 0}})
        found = result.issues.as_dicts()
        self.assertEqual(len(found), 1)
        self.assertIn("place", found[0]["message"])
        self.assertIn("so its default applies", found[0]["message"])
        self.assertTrue(files_holding(result.wired_folder, "## global-keep-it-short"))


class RenderedEntryTest(unittest.TestCase):
    def lines_of(self, fields: dict) -> List[str]:
        """Render one entry and give the lines below its heading."""
        render = wiring_file(MODULE_FOLDER, "activities", "shared", "render")
        return render.render_entry(Entry("sow-deep", "beds", fields)).splitlines()[2:]

    def test_each_text_is_one_line_in_the_order_of_the_form_and_the_wiring_is_not_shown(self) -> None:
        rule = {"why": "e", "except": "d", "never": "c", "do": "b", "when": "a", "wiring": {"platforms": ["mac"]}, "kind": "rule"}
        self.assertEqual(self.lines_of(rule), ["- When: a", "- Do: b", "- Never: c", "- Except: d", "- Why: e"])
        gotcha = {"do": "c", "cause": "b", "trap": "a", "kind": "gotcha"}
        self.assertEqual(self.lines_of(gotcha), ["- Trap: a", "- Cause: b", "- Do: c"])

    def test_a_rule_with_do_alone_is_one_line(self) -> None:
        self.assertEqual(self.lines_of({"kind": "rule", "do": "s"}), ["- Do: s"])


class ActivityFieldsTest(unittest.TestCase):
    def test_an_activity_skill_is_named_for_its_activity_and_amended_by_the_activity_s_name(self) -> None:
        handed = wiring_file(MODULE_FOLDER, "activities", "shared", "handed_activities")
        rule = Entry("sow-deep", "beds", {"kind": "rule", "do": "s", "activity": {"name": "sowing", "load_when": "Sowing.", "filetypes": [], "always_on": False}})
        skill = handed.activity_skill("sowing", [rule], "/beds")
        self.assertEqual(skill["name"], "activity-sowing")
        self.assertNotIn("text_name", skill)

    def test_an_activity_takes_its_fields_and_its_module_from_the_last_module_that_states_them(self) -> None:
        entries_module = wiring_file(MODULE_FOLDER, "activities", "shared", "activity_entries")

        def entry(name: str, module: str, load_when: str, filetypes: list) -> Entry:
            """Build one rule of the activity."""
            activity = {"name": "sowing", "load_when": load_when, "filetypes": filetypes, "always_on": False}
            return Entry(name, module, {"kind": "rule", "do": "s", "activity": activity})

        group = [entry("sowing-b", "first", "Load when sowing.", ["beds/*.md"]), entry("sowing-a", "second", "Load when sowing indoors.", [])]
        self.assertEqual(entries_module.load_when(group), "Load when sowing indoors.")
        self.assertEqual(entries_module.bringing_module(group), "second")
        self.assertEqual(entries_module.filetypes(group), ["beds/*.md"])
        self.assertEqual([item.name for item in entries_module.in_name_order(group)], ["sowing-a", "sowing-b"])


if __name__ == "__main__":
    unittest.main()
