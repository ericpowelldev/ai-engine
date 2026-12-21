"""Tests of wiring a temporary profile that loads content-type-activities, a fixture module with activities, and the stock agent module of one brand, on a temporary engine root and a temporary home, with the part of the predicted activities run through the engine's entry script."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, files_under, wire_temporary_profile, write_text
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.content.entry import Entry
from baseline.file_names import MODULES_FOLDER_NAME
from baseline.issues.issues import Issues
from lib.forms.orientation_report_part import script_part_line
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared"
CONTENT_MODULE = FIXTURES / "seed-catalogue"
READER_MODULE = FIXTURES / "form-reader"
HANDED_FILE = "form-reader/handed.json"

# The stock agent module of a brand, and its brand, found by the module's name `agent-<brand>`.
AGENT_MODULE_FOLDER = sorted((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME).glob("agent-*"))[0]
BRAND = AGENT_MODULE_FOLDER.name[len("agent-") :]
TIMEOUT_SECONDS = 30

# The forms that this module hands for other modules, not as offers, which no module reads unless the reader fixture loads.
MODULE_UNREAD = [
    {"source": f"handoff {name}", "message": f"handed by {MODULE_NAME}, and no loaded module reads it"}
    for name in ("worker_part", "orientation_report_part")
]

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
            LoadedModule(MODULE_FOLDER, settings=settings or {}),
            LoadedModule(CONTENT_MODULE),
            *([LoadedModule(READER_MODULE)] if with_reader else []),
            LoadedModule(AGENT_MODULE_FOLDER, settings={"install_plugins": False}),
        ]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="seeds")
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def test_activities_become_pieces_and_always_on_text_with_only_the_listed_issues(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), MODULE_UNREAD)
        wired = result.wired_folder
        cataloguing = files_holding(wired, "## cataloguing-label-packets")
        self.assertEqual(len(cataloguing), 1)
        piece_text = (wired / cataloguing[0]).read_text(encoding="utf-8")
        for expected in ("Load when cataloguing returned seeds.", "Why: An unlabelled packet cannot be lent again.", "- Do: Write the labels in pencil."):
            self.assertIn(expected, piece_text)
        self.assertNotIn("impact", piece_text)
        self.assertEqual(len([path for path in files_holding(wired, "catalogue/**/*.csv") if path not in cataloguing]), 2)
        self.assertEqual(len(files_holding(wired, "## germination-count-trays")), 1)
        always_on = files_holding(wired, "## global-keep-it-short")
        self.assertEqual(len(always_on), 1)
        self.assertEqual(files_holding(wired, "global-report-changes"), [])
        patterns = json.loads((wired / MODULE_NAME / "activity-patterns.json").read_text(encoding="utf-8"))
        self.assertEqual(patterns, {"activities": {"cataloguing": ["catalogue/**/*.csv"]}})

    def test_the_forms_for_other_modules_are_handed_and_the_predicted_activities_run_through_the_entry_script(self) -> None:
        result = self.wire(with_reader=True)
        self.assertEqual(result.issues.as_dicts(), [])
        handed = json.loads((result.wired_folder / HANDED_FILE).read_text(encoding="utf-8"))
        self.assertEqual([part["content_type"] for part in handed["worker_part"]], ["activities"])
        self.assertIn("## global-report-changes", handed["worker_part"][0]["text"])
        self.assertNotIn("global-keep-it-short", handed["worker_part"][0]["text"])
        self.assertEqual(handed["entry_metadata"], [{"content_type": "activities", "name": "cataloguing-label-packets", "kind": "rule", "metadata": {"impact": 6, "date": "2026-01-10"}}])
        [part] = handed["orientation_report_part"]
        folder = self.root / "seed-bank"
        for path in ("catalogue/beans.csv", "catalogue/old/peas.csv", "notes.md", ".archive/catalogue/x.csv"):
            write_text(folder / path, "x")
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        line = script_part_line(self.engine, result.wired_folder, part, folder)
        done = subprocess.run(["bash", "-c", line], capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(done.stdout.splitlines()[-1], "- cataloguing: matches catalogue/beans.csv and 1 more")

    def test_an_option_place_that_is_no_whole_number_hands_no_always_on_text_with_an_issue(self) -> None:
        result = self.wire({"place": "first"})
        found = [issue for issue in result.issues.as_dicts() if issue not in MODULE_UNREAD]
        self.assertEqual(len(found), 1)
        self.assertIn("place", found[0]["message"])
        self.assertEqual(files_holding(result.wired_folder, "## global-keep-it-short"), [])


class ActivityFieldsTest(unittest.TestCase):
    def test_an_activity_takes_its_fields_and_its_module_from_the_last_module_that_states_them(self) -> None:
        wirings = load_wiring([SimpleNamespace(name=MODULE_NAME, folder=str(MODULE_FOLDER))], BRAND, Issues())
        handed = importlib.import_module(wirings[0].connectors[PHASE_HAND][0].function.__module__)
        entries_module = importlib.import_module(handed.__name__.rsplit(".", 1)[0] + ".activity_entries")

        def entry(name: str, module: str, load_when: str, filetypes: list) -> Entry:
            activity = {"name": "sowing", "load_when": load_when, "filetypes": filetypes, "always_on": False}
            return Entry(name, module, {"kind": "rule", "statement": "s", "activity": activity})

        group = [entry("sowing-b", "first", "Load when sowing.", ["beds/*.md"]), entry("sowing-a", "second", "Load when sowing indoors.", [])]
        self.assertEqual(entries_module.load_when(group), "Load when sowing indoors.")
        self.assertEqual(entries_module.bringing_module(group), "second")
        self.assertEqual(entries_module.filetypes(group), ["beds/*.md"])
        self.assertEqual([item.name for item in entries_module.in_name_order(group)], ["sowing-a", "sowing-b"])


if __name__ == "__main__":
    unittest.main()
