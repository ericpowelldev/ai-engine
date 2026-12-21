"""Tests of the headings of a text and the section under one heading."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.documents.headings import Heading, headings, section_text

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT = (
    "---\n"
    "name: shop\n"
    "---\n"
    "# Shop\n"
    "Intro.\n"
    "## Opening\n"
    "Unlock the door.\n"
    "### Detail\n"
    "Turn the key twice.\n"
    "```\n"
    "## Not a heading\n"
    "```\n"
    "## Closing\n"
    "Lock the door.\n"
)

# CORE - HEADINGS TESTS ---------------------------------------------------------------- #


class HeadingsTest(unittest.TestCase):
    def test_headings_outside_fences_are_listed_with_their_level(self) -> None:
        found = headings(["# One", "text", "```", "# Fenced", "```", "###  Three  ", "####### seven"])
        self.assertEqual(found, [Heading(0, 1, "One"), Heading(5, 3, "Three")])

    def test_a_section_runs_to_the_next_heading_of_its_level_or_higher(self) -> None:
        self.assertEqual(section_text(DOCUMENT, "Opening"), "Unlock the door.\n### Detail\nTurn the key twice.\n```\n## Not a heading\n```")
        self.assertEqual(section_text(DOCUMENT, "Closing"), "Lock the door.")

    def test_no_heading_gives_the_whole_text_without_its_frontmatter(self) -> None:
        whole = section_text(DOCUMENT)
        self.assertTrue(whole.startswith("# Shop"))
        self.assertNotIn("name: shop", whole)

    def test_an_absent_heading_gives_none(self) -> None:
        self.assertIsNone(section_text(DOCUMENT, "Not a heading"))
        self.assertIsNone(section_text(DOCUMENT, "Missing"))


if __name__ == "__main__":
    unittest.main()
