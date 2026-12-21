"""Tests of splitting files into areas, and of a finding's line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lib.audits.areas import Segment, area_id, segment_text, split_into_areas
from lib.audits.findings import Finding, render_finding

# CORE - AREAS ---------------------------------------------------------------- #


class SplitIntoAreasTest(unittest.TestCase):
    def test_files_that_fit_share_an_area_until_it_is_full(self) -> None:
        areas = split_into_areas([("a", "12345\n"), ("b", "123\n"), ("c", "1\n")], 10)
        self.assertEqual([[segment.path for segment in area] for area in areas], [["a", "b"], ["c"]])
        self.assertTrue(all(sum(segment.chars for segment in area) <= 10 for area in areas))

    def test_a_larger_file_starts_its_own_area_and_is_split_between_lines(self) -> None:
        big = "aaaa\nbbbb\ncccc\n"
        areas = split_into_areas([("small", "x\n"), ("big", big), ("after", "y\n")], 10)
        self.assertEqual(areas[0], [Segment("small", 1, 1, 2)])
        self.assertEqual(areas[1], [Segment("big", 1, 2, 10)])
        self.assertEqual(areas[2], [Segment("big", 3, 3, 5), Segment("after", 1, 1, 2)])

    def test_a_line_over_the_limit_is_an_area_of_its_own(self) -> None:
        areas = split_into_areas([("long", "x" * 30 + "\nend\n")], 10)
        self.assertEqual(areas, [[Segment("long", 1, 1, 31)], [Segment("long", 2, 2, 4)]])

    def test_an_empty_file_is_one_segment_with_no_lines(self) -> None:
        self.assertEqual(split_into_areas([("empty", "")], 10), [[Segment("empty", 1, 0, 0)]])
        self.assertEqual(split_into_areas([], 10), [])

    def test_area_ids_count_from_one(self) -> None:
        self.assertNotEqual(area_id(1), area_id(2))
        self.assertTrue(area_id(3).endswith("3"))

    def test_a_segment_s_text_is_its_lines(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "f.md").write_text("one\ntwo\nthree\n", encoding="utf-8")
            self.assertEqual(segment_text(Path(folder), Segment("f.md", 2, 3, 0)), "two\nthree\n")
            self.assertIsNone(segment_text(Path(folder), Segment("missing.md", 1, 1, 0)))


# CORE - FINDINGS ---------------------------------------------------------------- #


class RenderFindingTest(unittest.TestCase):
    def test_the_place_shows_the_line_only_with_a_path(self) -> None:
        self.assertEqual(render_finding(Finding("layout", "a.md", 3, "bad")), "layout: a.md:3: bad")
        self.assertEqual(render_finding(Finding("layout", "a.md", 0, "bad")), "layout: a.md: bad")
        self.assertEqual(render_finding(Finding("layout", "", 4, "bad")), "layout: bad")


if __name__ == "__main__":
    unittest.main()
