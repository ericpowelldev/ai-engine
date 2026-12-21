"""Tests of wiring a temporary profile that loads content-outside-changes, a fixture module that writes notes and claims a place, and the agent module of a brand, on a temporary engine root and a temporary home: the changes made outside the wiring between two wirings are the listed issues and one part for the orientation report, and the options turn the comparison off and ignore patterns."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_brand, wire_temporary_profile, write_text
from baseline.connectors.wire_profile import WireProfileResult
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "shop-notes"
BRAND = stock_brand()
SOURCE = module_source(MODULE_FOLDER)

CLAIM_ISSUE = {"source": SOURCE, "message": "the handoff outside_changes_claim: the value's path leaves the wired folder, so it claims nothing"}
# HELPERS ---------------------------------------------------------------- #


def change_issue(text: str) -> Dict[str, str]:
    """Build one issue of this module."""
    return {"source": SOURCE, "message": text}


# VARIABLES ---------------------------------------------------------------- #

FIXTURE = load_python_file(FIXTURE_MODULE / "wiring" / "shared" / "connectors.py", once=True)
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
        modules = [LoadedModule(MODULE_FOLDER, options=settings or {}), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND))]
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
        ]
        self.assertEqual(second.issues.as_dicts(), expected)
        self.assertNotIn("Closed on Sundays.", (second.wired_folder / OPENING).read_text(encoding="utf-8"))
        self.assertTrue((second.wired_folder / CLOSING).is_file())
        self.assertEqual((second.wired_folder / STRAY_NAME).read_text(encoding="utf-8"), STRAY_TEXT)
        third = self.wire()
        self.assertEqual(third.issues.as_dicts(), [CLAIM_ISSUE, change_issue(f"the file {ADDED} was added outside the wiring")])

    def test_no_comparison_while_compare_is_false_and_an_ignored_pattern_is_left_out(self) -> None:
        self.change_outside(self.wire().wired_folder)
        self.assertEqual(self.wire({"compare": False}).issues.as_dicts(), [CLAIM_ISSUE])
        self.change_outside(self.wire().wired_folder)
        ignored = self.wire({"ignore": ["notes/*"]})
        self.assertEqual(ignored.issues.as_dicts(), [CLAIM_ISSUE])

    def test_options_of_the_wrong_form_take_their_defaults_with_an_issue_each_and_the_comparison_goes_on(self) -> None:
        self.change_outside(self.wire().wired_folder)
        own = [issue for issue in self.wire({"compare": "yes", "ignore": "notes"}).issues.as_dicts() if issue["source"] == SOURCE and issue != CLAIM_ISSUE]
        messages = [issue["message"] for issue in own]
        for message, name in zip(messages, ("compare", "ignore")):
            self.assertIn(f"the option {name} is not ", message)
            self.assertIn("so its default applies", message)
        self.assertTrue(any("outside the wiring" in message for message in messages[2:]))


if __name__ == "__main__":
    unittest.main()
