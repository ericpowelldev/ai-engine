"""Tests of the limits' rules: the tier of a worker, the steps of the soft token limit, the turn limit, and the parts and the size of a brief."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "limits_test_case.py", once=True)

RULES = kit.RULES
LARGEST = kit.LARGEST
SMALLEST = kit.SMALLEST
PARTS = RULES.BRIEF_PARTS
WORKER = f"worker-{SMALLEST}"

# HELPERS ---------------------------------------------------------------- #


def brief_with(parts, form: str = "{name}: label the jars.") -> str:
    """Write a brief with a line for each part, in the form given."""
    return "\n".join(form.format(name=name) for name in parts)


# CORE - TESTS ---------------------------------------------------------------- #


class RulesTest(unittest.TestCase):
    def test_a_type_names_its_tier_as_its_last_part_and_any_other_counts_as_the_largest(self) -> None:
        self.assertEqual(RULES.tier_of_worker(f"worker-{SMALLEST}"), SMALLEST)
        for worker_type in ("Explore", "", SMALLEST, "worker-huge"):
            self.assertEqual(RULES.tier_of_worker(worker_type), LARGEST)

    def test_each_step_of_the_soft_token_limit_is_noted_once(self) -> None:
        limits = {"soft_tokens": 100, "token_step": 50, "turns": 0}
        self.assertEqual(RULES.token_verdict(99, limits, 0), (None, 0))
        verdict, step = RULES.token_verdict(100, limits, 0)
        self.assertEqual((verdict.block, step), (False, 1))
        self.assertEqual(RULES.token_verdict(149, limits, step), (None, step))
        self.assertEqual(RULES.token_verdict(260, limits, step)[1], 4)

    def test_the_turn_limit_blocks_from_its_count_and_zero_means_none(self) -> None:
        limits = {"soft_tokens": 1, "token_step": 1, "turns": 3}
        self.assertIsNone(RULES.turn_verdict(2, limits))
        self.assertTrue(RULES.turn_verdict(3, limits).block)
        self.assertIsNone(RULES.turn_verdict(500, dict(limits, turns=0)))


class BriefTest(unittest.TestCase):
    def test_a_whole_brief_within_the_limit_gives_no_note(self) -> None:
        brief = brief_with(PARTS)
        self.assertIsNone(RULES.brief_verdict(WORKER, brief, len(brief)))

    def test_a_part_counts_in_any_case_and_with_the_marks_of_bold_a_list_or_a_heading(self) -> None:
        for form in ("**{name}:** jars", "**{name}**: jars", "__{name}__: jars", "- {name}: jars", "* **{name}:** jars", "2. {name}: jars", "### {name}:\njars", "  {name}: jars"):
            with self.subTest(form=form):
                self.assertEqual(RULES.missing_parts(brief_with(PARTS, form)), [])
                self.assertEqual(RULES.missing_parts(brief_with(PARTS, form).upper()), [])

    def test_a_name_within_a_line_or_without_its_colon_does_not_count(self) -> None:
        for form in ("The {name}: jars", "{name} jars", "## {name}\njars", "{name} of the jars: all"):
            with self.subTest(form=form):
                self.assertEqual(RULES.missing_parts(brief_with(PARTS, form)), list(PARTS))

    def test_each_missing_part_is_named_and_no_other(self) -> None:
        verdict = RULES.brief_verdict(WORKER, brief_with(PARTS[:-2]), 0)
        self.assertFalse(verdict.block)
        self.assertEqual(verdict.text, RULES.MISSING_PARTS_NOTE.format(worker=WORKER, parts=", ".join(PARTS[-2:])))

    def test_a_brief_over_the_limit_is_noted_with_its_size_and_a_limit_of_zero_means_none(self) -> None:
        brief = brief_with(PARTS)
        limit = len(brief) - 1
        self.assertEqual(RULES.brief_verdict(WORKER, brief, limit).text, RULES.LONG_BRIEF_NOTE.format(worker=WORKER, size=len(brief), limit=limit))
        self.assertIsNone(RULES.brief_verdict(WORKER, brief, 0))

    def test_a_brief_that_lacks_a_part_and_is_too_long_gives_both_notes(self) -> None:
        brief = brief_with(PARTS[1:])
        lines = RULES.brief_verdict(WORKER, brief, 1).text.splitlines()
        self.assertEqual(lines, [RULES.MISSING_PARTS_NOTE.format(worker=WORKER, parts=PARTS[0]), RULES.LONG_BRIEF_NOTE.format(worker=WORKER, size=len(brief), limit=1)])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
