"""Tests of finding the code fences of a text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.documents.fences import fenced_line_indexes, fenced_spans, is_fenced

# CORE - FENCES TESTS ---------------------------------------------------------------- #


class FencesTest(unittest.TestCase):
    def test_a_fence_covers_its_lines_with_the_lines_that_open_and_close_it(self) -> None:
        lines = ["a", "```text", "inside", "```", "b"]
        self.assertEqual(fenced_line_indexes(lines), {1, 2, 3})

    def test_a_fence_closes_only_on_its_own_character_at_its_length_or_longer(self) -> None:
        lines = ["````", "```", "~~~", "````", "after"]
        self.assertEqual(fenced_line_indexes(lines), {0, 1, 2, 3})

    def test_an_indented_fence_counts_and_an_unclosed_one_runs_to_the_end(self) -> None:
        self.assertEqual(fenced_line_indexes(["a", "  ~~~", "b", "c"]), {1, 2, 3})

    def test_spans_cover_the_fenced_characters_and_positions_are_told_apart(self) -> None:
        text = "a\n```\nx\n```\nb\n"
        spans = fenced_spans(text)
        self.assertEqual(spans, [(2, 12)])
        self.assertFalse(is_fenced(spans, text.index("a")))
        self.assertTrue(is_fenced(spans, text.index("x")))
        self.assertFalse(is_fenced(spans, text.index("b")))


if __name__ == "__main__":
    unittest.main()
