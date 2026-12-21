"""Tests of rewriting the pointers of a text to the paths of documents."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.documents.pointers import rewrite_pointers

# CONSTANTS ---------------------------------------------------------------- #

POINTERS = {"proofing.md": "/wired/documents/proofing.md"}

# CORE - POINTERS TESTS ---------------------------------------------------------------- #


class RewritePointersTest(unittest.TestCase):
    def test_a_name_in_backticks_and_a_link_target_become_the_path_and_an_anchor_stays(self) -> None:
        text = "Read `proofing.md`, or [the notes](proofing.md#rest) and [all](proofing.md)."
        expected = "Read `/wired/documents/proofing.md`, or [the notes](/wired/documents/proofing.md#rest) and [all](/wired/documents/proofing.md)."
        self.assertEqual(rewrite_pointers(text, POINTERS), expected)

    def test_a_pointer_to_any_other_name_stays(self) -> None:
        text = "Keep `other.md`, `proofing`, [a](other.md#x), and [b](https://example.com/proofing.md)."
        self.assertEqual(rewrite_pointers(text, POINTERS), text)

    def test_no_pointers_leave_the_text_as_it_is(self) -> None:
        text = "Read `proofing.md`."
        self.assertEqual(rewrite_pointers(text, {}), text)


if __name__ == "__main__":
    unittest.main()
