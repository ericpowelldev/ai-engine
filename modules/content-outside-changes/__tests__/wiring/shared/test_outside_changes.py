"""Tests of wiring a temporary profile that loads content-outside-changes, a fixture module that writes notes and claims a place, and the agent module of a brand, on a temporary engine root and a temporary home: the changes made outside the wiring between two wirings are the listed issues and one part for the orientation report, and the options turn the comparison off and ignore patterns."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_brand, wire_temporary_profile, write_text
from baseline.connectors.wire_profile import WireProfileResult
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "shop-notes"
BRAND = stock_brand()
SOURCE = module_source(MODULE_FOLDER)

CLAIM_ISSUE = {"source": SOURCE, "message": "the handoff outside_changes_claim: the value's path leaves the wired folder, so it claims nothing"}
UNREAD_REPORT_PART_ISSUE = {"source": "handoff orientation_report_part", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}

# HELPERS ---------------------------------------------------------------- #


def load_fixture():
    """Import the fixture module's connectors file by its path, writing no bytecode beside it."""
    spec = importlib.util.spec_from_file_location("outside_changes_fixture", FIXTURE_MODULE / "wiring" / "shared" / "connectors.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


def change_issue(text: str) -> Dict[str, str]:
    """Build one issue of this module."""
    return {"source": SOURCE, "message": text}


# VARIABLES ---------------------------------------------------------------- #

FIXTURE = load_fixture()
OPENING, CLOSING = list(FIXTURE.NOTES)
ADDED = "notes/extra.md"
STRAY_NAME = "stray.txt"
STRAY_TEXT = "At the root.\n"

# CORE - TESTS ---------------------------------------------------------------- #


class OutsideChangesWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Dict = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, settings=settings or {}), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(self.root, BRAND, modules, profile_name="shop").result

    def change_outside(self, wired: Path) -> None:
        """Change a note, remove another, and add a note, a claimed note, and a file at the root of the wired folder."""
        with open(wired / OPENING, "a", encoding="utf-8") as note:
            note.write("Closed on Sundays.\n")
        (wired / CLOSING).unlink()
        write_text(wired / ADDED, "A note of its own.\n")
        write_text(wired / FIXTURE.CLAIMED_PATTERN.replace("*", "kept.md"), "Kept.\n")
        write_text(wired / STRAY_NAME, STRAY_TEXT)

    def test_the_changes_made_outside_are_the_listed_issues_and_the_changed_files_are_written_again(self) -> None:
        first = self.wire()
        self.assertEqual(first.issues.as_dicts(), [CLAIM_ISSUE])
        self.change_outside(first.wired_folder)
        second = self.wire()
        expected: List[Dict[str, str]] = [
            CLAIM_ISSUE,
            change_issue(f"the file {CLOSING} was removed outside the wiring, and {module_source(FIXTURE_MODULE)} wrote it"),
            change_issue(f"the file {ADDED} was added outside the wiring"),
            change_issue(f"the file {OPENING} was changed outside the wiring, and {module_source(FIXTURE_MODULE)} wrote it"),
            UNREAD_REPORT_PART_ISSUE,
        ]
        self.assertEqual(second.issues.as_dicts(), expected)
        self.assertNotIn("Closed on Sundays.", (second.wired_folder / OPENING).read_text(encoding="utf-8"))
        self.assertTrue((second.wired_folder / CLOSING).is_file())
        self.assertEqual((second.wired_folder / STRAY_NAME).read_text(encoding="utf-8"), STRAY_TEXT)
        third = self.wire()
        self.assertEqual(third.issues.as_dicts(), [CLAIM_ISSUE, change_issue(f"the file {ADDED} was added outside the wiring"), UNREAD_REPORT_PART_ISSUE])

    def test_no_comparison_while_compare_is_false_and_an_ignored_pattern_is_left_out(self) -> None:
        self.change_outside(self.wire().wired_folder)
        self.assertEqual(self.wire({"compare": False}).issues.as_dicts(), [CLAIM_ISSUE])
        self.change_outside(self.wire().wired_folder)
        ignored = self.wire({"ignore": ["notes/*"]})
        self.assertEqual(ignored.issues.as_dicts(), [CLAIM_ISSUE])

    def test_options_that_cannot_be_used_are_an_issue_each_and_nothing_is_compared(self) -> None:
        self.change_outside(self.wire().wired_folder)
        own = [issue for issue in self.wire({"compare": "yes", "ignore": "notes"}).issues.as_dicts() if issue["source"] == SOURCE and issue != CLAIM_ISSUE]
        self.assertEqual([issue["message"] for issue in own], ["compare must be true or false, so nothing is compared", "ignore must be a list of patterns, so nothing is compared"])


if __name__ == "__main__":
    unittest.main()
