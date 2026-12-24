"""Tests of the values of `when` that each result and each fact of a check allow."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BEFORE_AN_ACTION = {"before_write", "before_shell"}

# VARIABLES ---------------------------------------------------------------- #

WHEN_VALUES = wiring_file(MODULE_FOLDER, "checks", "shared", "when_values")

# HELPERS ---------------------------------------------------------------- #


def allowed(**fields) -> set:
    """Give the values of `when` at which a check with these fields has no problem."""
    return {when for when in WHEN_VALUES.WHEN_VALUES if not WHEN_VALUES.combination_problems({"on_finding": "warns", **fields, "when": when})}


# CORE - TESTS ---------------------------------------------------------------- #


class WhenValuesTest(unittest.TestCase):
    def test_a_warning_and_a_block_have_every_value_a_pause_and_a_correction_only_their_own(self) -> None:
        every = set(WHEN_VALUES.WHEN_VALUES)
        cases = (("warns", every), ("blocks", every), ("pauses", BEFORE_AN_ACTION), ("corrects", {"after_write"}))
        for on_finding, whens in cases:
            with self.subTest(on_finding=on_finding):
                self.assertEqual(allowed(on_finding=on_finding), whens)

    def test_the_texts_are_given_before_a_write_and_the_message_at_all_but_the_ends_of_a_session(self) -> None:
        self.assertEqual(allowed(needs=["new_text"]), {"before_write"})
        self.assertEqual(allowed(needs=["old_text"]), {"before_write"})
        self.assertEqual(allowed(needs=["prompt"]), set(WHEN_VALUES.WHEN_VALUES) - {"session_start", "session_end"})

    def test_file_patterns_are_given_only_where_the_action_writes_a_file(self) -> None:
        self.assertEqual(allowed(filetypes=["labels/*.txt"]), set(WHEN_VALUES.FILE_WHEN_VALUES))

    def test_each_wrong_part_is_a_problem_of_its_own(self) -> None:
        problems = WHEN_VALUES.combination_problems({"when": "after_shell", "on_finding": "pauses", "needs": ["new_text", "prompt", "old_text"]})
        self.assertEqual([word for problem in problems for word in ("pauses", "new_text", "old_text", "prompt") if word in problem], ["pauses", "new_text", "old_text"])

    def test_only_a_check_away_from_the_prompt_needs_the_transcript(self) -> None:
        self.assertFalse(WHEN_VALUES.needs_transcript({"when": "prompt", "needs": ["prompt"]}))
        self.assertTrue(WHEN_VALUES.needs_transcript({"when": "before_shell", "needs": ["prompt"]}))
        self.assertFalse(WHEN_VALUES.needs_transcript({"when": "before_write", "needs": ["new_text"]}))


if __name__ == "__main__":
    unittest.main()
