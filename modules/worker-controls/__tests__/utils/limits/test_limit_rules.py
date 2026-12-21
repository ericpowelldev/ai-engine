"""Tests of the limits' rules: the tier of a worker, the steps of the soft token limit, and the turn limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "limits_test_case.py", once=True)

RULES = kit.RULES
LARGEST = kit.LARGEST
SMALLEST = kit.SMALLEST

# CORE - TESTS ---------------------------------------------------------------- #


class RulesTest(unittest.TestCase):
    def test_a_type_names_its_tier_as_its_last_part_and_any_other_counts_as_the_largest(self) -> None:
        self.assertEqual(RULES.tier_of_worker(f"worker-{SMALLEST}"), SMALLEST)
        for worker_type in ("Explore", "", SMALLEST, "worker-huge"):
            self.assertEqual(RULES.tier_of_worker(worker_type), LARGEST)

    def test_each_step_of_the_soft_token_limit_is_noted_once(self) -> None:
        limits = {"soft_token_limit": 100, "soft_token_step": 50, "turn_limit": 0}
        self.assertEqual(RULES.token_verdict(99, limits, 0), (None, 0))
        verdict, step = RULES.token_verdict(100, limits, 0)
        self.assertEqual((verdict.block, step), (False, 1))
        self.assertEqual(RULES.token_verdict(149, limits, step), (None, step))
        self.assertEqual(RULES.token_verdict(260, limits, step)[1], 4)

    def test_the_turn_limit_blocks_from_its_count_and_zero_means_none(self) -> None:
        limits = {"soft_token_limit": 1, "soft_token_step": 1, "turn_limit": 3}
        self.assertIsNone(RULES.turn_verdict(2, limits))
        self.assertTrue(RULES.turn_verdict(3, limits).block)
        self.assertIsNone(RULES.turn_verdict(500, dict(limits, turn_limit=0)))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
