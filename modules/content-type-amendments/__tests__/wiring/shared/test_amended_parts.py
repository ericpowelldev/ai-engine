"""Tests of the final text of an amendable part, and of a text with its named parts amended."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

PARTS_FILE = Path(__file__).resolve().parents[3] / "wiring" / "shared" / "amended_parts.py"

# HELPERS ---------------------------------------------------------------- #


def load_parts_module():
    """Load the file of amended parts by its path, since a wiring folder is no package."""
    spec = importlib.util.spec_from_file_location("amended_parts_under_test", str(PARTS_FILE))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parts = load_parts_module()


def action(kind: str, text: str = "") -> dict:
    """Build one action on a part."""
    return {"action": kind, "text": text}


# CORE - TESTS ---------------------------------------------------------------- #


class FinalTextTest(unittest.TestCase):
    def test_the_last_replacement_wins_and_every_addition_follows_it_in_load_order(self) -> None:
        actions = [action(parts.ACTION_ADDS, "one"), action(parts.ACTION_REPLACES, "first"), action(parts.ACTION_REPLACES, "second"), action(parts.ACTION_ADDS, "two")]
        self.assertEqual(parts.final_text("original", actions), parts.PART_SEPARATOR.join(["second", "one", "two"]))

    def test_a_removal_after_every_addition_empties_the_part_and_an_addition_after_it_keeps_the_part(self) -> None:
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_ADDS, "one"), action(parts.ACTION_REMOVES)]), "")
        kept = parts.final_text("original", [action(parts.ACTION_REMOVES), action(parts.ACTION_ADDS, "one")])
        self.assertEqual(kept, parts.PART_SEPARATOR.join(["original", "one"]))


class AmendPartsTest(unittest.TestCase):
    def test_every_stretch_of_a_part_gets_the_final_text_of_the_first_and_a_fenced_marker_stays_literal(self) -> None:
        text = (
            "<!-- amendable: Tip -->\nfirst\n<!-- /amendable -->\n"
            "```\n<!-- amendable: Tip -->\nshown\n<!-- /amendable -->\n```\n"
            "<!-- amendable: Tip -->\nsecond\n<!-- /amendable -->\n"
        )
        amended, marked = parts.amend_parts(text, {"Tip": [action(parts.ACTION_ADDS, "more")], "Absent": [action(parts.ACTION_ADDS, "x")]})
        self.assertEqual(marked, {"Tip"})
        self.assertEqual(amended.count("first\n\nmore"), 2)
        self.assertNotIn("second", amended)
        self.assertIn("shown", amended)


if __name__ == "__main__":
    unittest.main()
