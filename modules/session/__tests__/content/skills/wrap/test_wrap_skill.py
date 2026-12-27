"""Tests of the text of the skill `wrap`: the parts that other modules amend, and the offer that stays last whatever they add."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SKILL_FILE = Path(__file__).resolve().parents[4] / "content" / "skills" / "wrap" / "README.md"
PART_PATTERN = re.compile(r"<!-- amendable: (?P<name>[^>]+?) -->\n(?P<text>.*?)<!-- /amendable -->", re.DOTALL)
OFFER_HEADING = "\n## The offer\n"
ANSWER_HEADING = "\n## After the answer\n"

# CORE - TESTS ---------------------------------------------------------------- #


class WrapSkillTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_FILE.read_text(encoding="utf-8")
        self.parts = list(PART_PATTERN.finditer(self.text))

    def test_each_part_that_other_modules_amend_is_marked_once_under_its_own_heading(self) -> None:
        self.assertEqual([part["name"] for part in self.parts], ["Collect", "Records", "Report"])
        for part in self.parts:
            with self.subTest(part=part["name"]):
                self.assertTrue(self.text[: part.start()].rstrip().endswith(f"## {part['name']}"))
                self.assertTrue(part["text"].strip())

    def test_the_offer_and_what_follows_its_answer_come_after_every_part_that_can_grow(self) -> None:
        offer, answer = self.text.index(OFFER_HEADING), self.text.index(ANSWER_HEADING)
        self.assertGreater(offer, self.parts[-1].end() - 1)
        self.assertGreater(answer, offer)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
