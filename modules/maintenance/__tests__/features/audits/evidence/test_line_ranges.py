"""Tests of splitting a file into runs of lines."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

line_ranges = import_module_file(EVIDENCE_FOLDER / "line_ranges.py")

# CORE - LINE RANGES ---------------------------------------------------------------- #


class SplitIntoLineRangesTest(unittest.TestCase):
    def test_a_file_within_the_limit_is_one_range(self) -> None:
        self.assertEqual(line_ranges.split_into_line_ranges(["12345\n", "123\n"], 10), [(1, 2)])

    def test_a_larger_file_is_split_between_lines(self) -> None:
        self.assertEqual(line_ranges.split_into_line_ranges(["aaaa\n", "bbbb\n", "cccc\n"], 10), [(1, 2), (3, 3)])

    def test_a_line_over_the_limit_is_a_range_of_its_own(self) -> None:
        self.assertEqual(line_ranges.split_into_line_ranges(["x" * 30 + "\n", "end\n"], 10), [(1, 1), (2, 2)])

    def test_a_file_with_no_lines_gives_no_range(self) -> None:
        self.assertEqual(line_ranges.split_into_line_ranges([], 10), [])


if __name__ == "__main__":
    unittest.main()
