"""Tests of the caps on content: the size to cut to, the two warnings, and the percentage that a limits object holds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from types import MappingProxyType

from lib.options.caps import CUT_PERCENT_KEY, cut_percent_in, cut_size, hard_cap_warning, soft_cap_warning
from lib.options.headroom import with_headroom

# CONSTANTS ---------------------------------------------------------------- #

PERCENT = 30
HARD_CAP = 2000

# CORE - TESTS ---------------------------------------------------------------- #


class CutSizeTest(unittest.TestCase):
    def test_the_size_to_cut_to_is_the_cap_less_the_cut_percentage(self):
        for cap in (7, 100, HARD_CAP):
            self.assertEqual(cut_size(cap, PERCENT), with_headroom(cap, PERCENT))
            self.assertLess(cut_size(cap, PERCENT), cap)

    def test_a_small_cap_never_cuts_to_nothing(self):
        for cap in (1, 2, 5):
            self.assertGreaterEqual(cut_size(cap, 99), 1)
            self.assertLessEqual(cut_size(cap, 99), cap)


class SoftCapWarningTest(unittest.TestCase):
    def test_a_size_at_its_cap_or_with_no_cap_gives_no_warning(self):
        self.assertIsNone(soft_cap_warning("the body", 100, 100, PERCENT))
        for no_cap in (0, None):
            self.assertIsNone(soft_cap_warning("the body", 100, no_cap, PERCENT))

    def test_a_size_above_its_cap_names_the_size_the_cap_and_the_size_to_cut_to(self):
        warning = soft_cap_warning("the body", 101, 100, PERCENT)
        for text in ("the body", "101", "100", str(cut_size(100, PERCENT))):
            self.assertIn(text, warning)
        self.assertNotIn("may not work", warning)

    def test_a_count_is_named_in_its_own_unit(self):
        self.assertIn("lines", soft_cap_warning("the log", 9, 4, PERCENT, unit="lines"))


class HardCapWarningTest(unittest.TestCase):
    def test_a_size_at_the_hard_cap_gives_no_warning(self):
        self.assertIsNone(hard_cap_warning("the body", HARD_CAP, HARD_CAP, None, PERCENT))

    def test_a_hard_cap_of_zero_or_none_gives_no_warning(self):
        for no_cap in (0, None):
            self.assertIsNone(hard_cap_warning("the body", HARD_CAP, no_cap, 100, PERCENT))

    def test_a_size_above_it_also_says_that_the_engine_may_not_work_as_expected(self):
        warning = hard_cap_warning("the body", HARD_CAP + 1, HARD_CAP, None, PERCENT)
        for text in ("the body", str(HARD_CAP + 1), str(HARD_CAP), str(cut_size(HARD_CAP, PERCENT)), "may not work as expected", "cut off"):
            self.assertIn(text, warning)

    def test_the_size_to_cut_to_is_the_one_of_the_soft_cap_where_there_is_one(self):
        for soft_cap, lowest_cap in ((100, 100), (HARD_CAP + 100, HARD_CAP), (None, HARD_CAP), (0, HARD_CAP)):
            with self.subTest(soft_cap=soft_cap):
                self.assertIn(f"at most {cut_size(lowest_cap, PERCENT)} characters", hard_cap_warning("the body", HARD_CAP + 1, HARD_CAP, soft_cap, PERCENT))

    def test_both_warnings_ask_for_an_offer_that_the_architect_approves(self):
        for warning in (soft_cap_warning("the body", 101, 100, PERCENT), hard_cap_warning("the body", HARD_CAP + 1, HARD_CAP, 100, PERCENT)):
            self.assertIn("offer the architect", warning)
            self.assertIn("approve", warning)


class NoCutPercentageTest(unittest.TestCase):
    def test_a_warning_without_a_percentage_names_no_size_to_cut_to(self):
        for warning in (soft_cap_warning("the body", 101, 100, None), hard_cap_warning("the body", HARD_CAP + 1, HARD_CAP, 100, None)):
            self.assertNotIn("a cut to", warning)

    def test_only_a_usable_percentage_of_a_limits_object_is_read(self):
        self.assertEqual(cut_percent_in({CUT_PERCENT_KEY: PERCENT}), PERCENT)
        for limits in ({}, {CUT_PERCENT_KEY: 100}, {CUT_PERCENT_KEY: -1}, {CUT_PERCENT_KEY: "5"}, None):
            self.assertIsNone(cut_percent_in(limits))

    def test_a_percentage_of_a_read_only_mapping_is_read(self):
        self.assertEqual(cut_percent_in(MappingProxyType({CUT_PERCENT_KEY: PERCENT})), PERCENT)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
