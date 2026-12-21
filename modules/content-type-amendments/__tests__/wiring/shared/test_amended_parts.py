"""Tests of the final text of an amendable part, and of a text with its named parts amended."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.content.entry import Entry
from baseline.issues.issues import Issues

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

# HELPERS ---------------------------------------------------------------- #

parts = wiring_file(MODULE_FOLDER, "shared", "amended_parts")
run = wiring_file(MODULE_FOLDER, "shared", "amendments_run")


def action(kind: str, text: str = "") -> dict:
    """Build one action on a part."""
    return {"action": kind, "text": text}


# CORE - TESTS ---------------------------------------------------------------- #


class FinalTextTest(unittest.TestCase):
    def test_each_single_action_works_on_the_part_s_own_text(self) -> None:
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_REPLACES, "new")]), "new")
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_REMOVES)]), "")
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_ADDS, "one")]), parts.PART_SEPARATOR.join(["original", "one"]))

    def test_actions_apply_in_load_order(self) -> None:
        actions = [action(parts.ACTION_ADDS, "one"), action(parts.ACTION_REPLACES, "first"), action(parts.ACTION_ADDS, "two")]
        self.assertEqual(parts.final_text("original", actions), parts.PART_SEPARATOR.join(["first", "two"]))
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_ADDS, "one"), action(parts.ACTION_REMOVES)]), "")

    def test_a_replacement_or_an_addition_after_a_removal_gives_that_text_alone(self) -> None:
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_REMOVES), action(parts.ACTION_REPLACES, "new")]), "new")
        self.assertEqual(parts.final_text("original", [action(parts.ACTION_REMOVES), action(parts.ACTION_ADDS, "one")]), "one")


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


class AmendTextTest(unittest.TestCase):
    def test_the_step_amends_with_a_fresh_issues_and_reports_an_unmarked_part_once_per_amending_module(self) -> None:
        sections = [{"part": "Tip", "action": "adds", "text": "more"}, {"part": "Gone", "action": "adds", "text": "x"}]
        entries = [Entry("a", "first", {"target": "doc", "parts": sections}), Entry("b", "second", {"target": "doc", "parts": sections[1:]})]
        facts = SimpleNamespace(name="doc", context=SimpleNamespace(content={run.CONTENT_TYPE: entries}))
        text = "<!-- amendable: Tip -->\nold\n<!-- /amendable -->"
        issues = Issues()
        self.assertIn("old\n\nmore", run.amend_text(text, facts, issues))
        self.assertEqual(len(issues.as_dicts()), 2)

    def test_a_text_with_no_marker_or_another_name_is_left_as_it_is_without_an_issue(self) -> None:
        sections = [{"part": "Tip", "action": "adds", "text": "more"}]
        context = SimpleNamespace(content={run.CONTENT_TYPE: [Entry("a", "first", {"target": "doc", "parts": sections})]})
        issues = Issues()
        self.assertEqual(run.amend_text("no markers", SimpleNamespace(name="doc", context=context), issues), "no markers")
        marked = "<!-- amendable: Tip -->\nold\n<!-- /amendable -->"
        self.assertEqual(run.amend_text(marked, SimpleNamespace(name="other", context=context), issues), marked)
        self.assertEqual(issues.as_dicts(), [])


if __name__ == "__main__":
    unittest.main()
