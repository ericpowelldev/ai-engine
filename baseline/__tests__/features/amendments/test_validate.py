"""Tests of the validator of an amendment file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path
from typing import Optional

from baseline.features.amendments.validate import validate

# CONSTANTS ---------------------------------------------------------------- #

FILES = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "amendments" / "files" / "content" / "amendments"

# CORE - TESTS ---------------------------------------------------------------- #


class ValidAmendmentTest(unittest.TestCase):
    def test_a_file_is_one_entry_named_by_its_absolute_path_with_its_parts_in_order(self) -> None:
        entries, problems = validate(FILES / "wrap.md", {})
        self.assertEqual((len(entries), problems), (1, []))
        self.assertEqual(entries[0]["name"], str((FILES / "wrap.md").resolve()))
        self.assertEqual(entries[0]["fields"]["target"], "wrap")
        self.assertEqual(
            entries[0]["fields"]["parts"],
            [
                {"part": "Records", "action": "adds", "text": "Bring the order book up to date."},
                {"part": "Report", "action": "replaces", "text": "- **Orders:** how many were taken."},
                {"part": "Notes", "action": "removes", "text": ""},
            ],
        )

    def test_a_file_in_a_folder_has_the_folder_in_its_target(self) -> None:
        targets = [validate(FILES / "order" / name, {})[0][0]["fields"]["target"] for name in ("README.md", "take.md")]
        self.assertEqual(targets, ["order--README", "order--take"])

    def test_a_section_over_the_cap_is_kept_with_one_warning(self) -> None:
        parts = validate(FILES / "wrap.md", {})[0][0]["fields"]["parts"]
        longest = max(len(part["text"]) for part in parts)
        entries, problems = validate(FILES / "wrap.md", {"part_chars": longest - 1})
        over = [part for part in parts if len(part["text"]) == longest]
        self.assertEqual((entries[0]["fields"]["parts"], len(problems)), (parts, len(over)))
        entries, problems = validate(FILES / "order" / "take.md", {"part_chars": 0})
        self.assertEqual((len(entries), len(problems)), (1, 1))


class InvalidAmendmentTest(unittest.TestCase):
    def assert_refused(self, name: str, *problems: Optional[str]) -> None:
        """Read a file that gives no entry and one problem for each given text, which the problem holds."""
        entries, found = validate(FILES / name, {})
        self.assertEqual((entries, len(found)), ([], len(problems)), found)
        for expected, problem in zip(problems, found):
            self.assertIn(expected, problem)

    def test_a_file_with_a_fault_of_form_and_a_section_over_the_cap_reports_both(self) -> None:
        entries, problems = validate(FILES / "wrong-field.md", {"part_chars": 0})
        self.assertEqual((entries, len(problems)), ([], 2), problems)

    def test_a_file_out_of_the_form_gives_its_problems_and_no_entry(self) -> None:
        self.assert_refused("bad-heading.md", "adds|removes|replaces", "no section")
        self.assert_refused("empty-add.md", "has no text", "must have no text")
        self.assert_refused("no-section.md", "must be a title", "no section")
        self.assert_refused("wrong-field.md", "place is no field")
        self.assert_refused("notes.txt", "markdown")
        self.assert_refused("order", "markdown")
        self.assert_refused("absent.md", "cannot read")


if __name__ == "__main__":
    unittest.main()
