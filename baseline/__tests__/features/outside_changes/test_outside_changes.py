"""Tests of wiring a temporary profile that loads a fixture module, which writes notes and claims a place, on a temporary engine root and a temporary home: the changes made outside the wiring between two wirings are the listed issues and one part for the orientation report, and the options turn the comparison off and ignore patterns."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, module_source, wire_temporary_profile, wiring_file, write_text
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.file_names import BASELINE_FOLDER_NAME

# CONSTANTS ---------------------------------------------------------------- #

FIXTURE_MODULE = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "outside_changes" / "shop-notes"
CLAIM_ISSUE = "the handoff outside_changes_claim: the value's path leaves the wired folder, so it claims nothing"

# HELPERS ---------------------------------------------------------------- #


def messages_of(result: WireProfileResult) -> List[str]:
    """Give the message of each issue of a wiring, each of which must name the baseline."""
    assert all(f"{os.sep}{BASELINE_FOLDER_NAME} (" in issue.source for issue in result.issues), result.issues.as_dicts()
    return [issue.message for issue in result.issues]


# HELPERS - SHARED VALUES ---------------------------------------------------------------- #

FIXTURE = wiring_file(FIXTURE_MODULE, "notes", "shared", "connectors")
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
        """Wire the profile with the given settings of the outside changes."""
        modules = [LoadedModule(Path("engine:baseline"), options={"outside_changes": settings or {}}), LoadedModule(FIXTURE_MODULE)]
        return wire_temporary_profile(self.root, "brandx", modules, profile_name="shop").result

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
        self.assertEqual(messages_of(first), [CLAIM_ISSUE])
        self.change_outside(first.wired_folder)
        second = self.wire()
        expected: List[str] = [
            CLAIM_ISSUE,
            f"the file {CLOSING} was removed outside the wiring, and {module_source(FIXTURE_MODULE)} wrote it",
            f"the file {ADDED} was added outside the wiring",
            f"the file {OPENING} was changed outside the wiring, and {module_source(FIXTURE_MODULE)} wrote it",
        ]
        self.assertEqual(messages_of(second), expected)
        self.assertNotIn("Closed on Sundays.", (second.wired_folder / OPENING).read_text(encoding="utf-8"))
        self.assertTrue((second.wired_folder / CLOSING).is_file())
        self.assertEqual((second.wired_folder / STRAY_NAME).read_text(encoding="utf-8"), STRAY_TEXT)
        third = self.wire()
        self.assertEqual(messages_of(third), [CLAIM_ISSUE, f"the file {ADDED} was added outside the wiring"])

    def test_no_comparison_while_compare_is_false_and_an_ignored_pattern_is_left_out(self) -> None:
        self.change_outside(self.wire().wired_folder)
        self.assertEqual(messages_of(self.wire({"compare": False})), [CLAIM_ISSUE])
        self.change_outside(self.wire().wired_folder)
        ignored = self.wire({"ignore": ["notes/*"]})
        self.assertEqual(messages_of(ignored), [CLAIM_ISSUE])

    def test_options_of_the_wrong_form_take_their_defaults_with_an_issue_each_and_the_comparison_goes_on(self) -> None:
        self.change_outside(self.wire().wired_folder)
        messages = [message for message in messages_of(self.wire({"compare": "yes", "ignore": "notes"})) if message != CLAIM_ISSUE]
        for message, name in zip(messages, ("compare", "ignore")):
            self.assertIn(f"the option {name} is not ", message)
            self.assertIn("so its default applies", message)
        self.assertTrue(any("outside the wiring" in message for message in messages[2:]))


if __name__ == "__main__":
    unittest.main()
