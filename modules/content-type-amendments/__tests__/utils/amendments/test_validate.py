"""Tests of the validator of an amendment file or a folder of them."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from typing import Optional

from baseline.content.validator import load_validator, run_validator

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "amendments"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "amendments"

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path, limits: Optional[dict] = None):
    """Run the real validator through the baseline's runner with the given limits, giving its entries and problems."""
    function, problem = load_validator(UTILS_FOLDER / "validate.py")
    assert function is not None, problem
    return run_validator(function, path, limits or {})


# CORE - TESTS ---------------------------------------------------------------- #


class PartLimitTest(unittest.TestCase):
    def test_a_section_over_the_limit_part_chars_is_left_out_and_the_others_stay(self) -> None:
        entries, _problems = run_on(FIXTURES / "wrap.md")
        parts = entries[0]["fields"]["parts"]
        shortest = min(len(part["text"]) for part in parts)
        within, problems = run_on(FIXTURES / "wrap.md", {"part_chars": shortest})
        kept = [part for part in parts if len(part["text"]) <= shortest]
        self.assertEqual(within[0]["fields"]["parts"], kept)
        self.assertEqual(len(problems), len(parts) - len(kept))

    def test_a_file_whose_every_section_is_over_the_limit_gives_no_entry(self) -> None:
        entries, problems = run_on(FIXTURES / "order" / "take.md", {"part_chars": 0})
        self.assertEqual(entries, [])
        self.assertTrue(problems)


class ValidAmendmentTest(unittest.TestCase):
    def test_a_file_is_one_entry_named_by_its_absolute_path_with_its_parts_in_order(self) -> None:
        entries, problems = run_on(FIXTURES / "wrap.md")
        self.assertEqual(problems, [])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], str((FIXTURES / "wrap.md").resolve()))
        fields = entries[0]["fields"]
        self.assertEqual(fields["target"], "wrap")
        self.assertEqual(
            fields["parts"],
            [
                {"part": "Records", "action": "adds", "text": "Bring the order book up to date."},
                {"part": "Report", "action": "replaces", "text": "- **Orders:** how many were taken."},
                {"part": "Notes", "action": "removes", "text": ""},
            ],
        )

    def test_a_folder_gives_one_entry_for_each_file_with_the_folder_in_its_target(self) -> None:
        entries, problems = run_on(FIXTURES / "order")
        self.assertEqual(problems, [])
        self.assertEqual([entry["fields"]["target"] for entry in entries], ["order--README", "order--take"])


class InvalidAmendmentTest(unittest.TestCase):
    def test_a_heading_that_is_not_part_and_action_is_reported(self) -> None:
        entries, problems = run_on(FIXTURES / "bad-heading.md")
        self.assertEqual(entries, [])
        self.assertTrue(any("adds|removes|replaces" in problem for problem in problems))

    def test_an_addition_without_text_and_a_removal_with_text_are_reported(self) -> None:
        entries, problems = run_on(FIXTURES / "empty-add.md")
        self.assertEqual(entries, [])
        self.assertTrue(any("has no text" in problem for problem in problems))
        self.assertTrue(any("must have no text" in problem for problem in problems))

    def test_a_file_without_a_section_is_reported(self) -> None:
        entries, problems = run_on(FIXTURES / "no-section.md")
        self.assertEqual(entries, [])
        self.assertTrue(any("no section" in problem for problem in problems))

    def test_a_file_that_is_not_markdown_or_is_missing_is_reported(self) -> None:
        for name in ("notes.txt", "absent.md"):
            entries, problems = run_on(FIXTURES / name)
            self.assertEqual((entries, len(problems)), ([], 1), name)


if __name__ == "__main__":
    unittest.main()
