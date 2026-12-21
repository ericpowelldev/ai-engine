"""Tests of the content steps: their order by stage and load order, and their run on a text."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from baseline.content.entry import Entry
from baseline.content.steps import STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS, TextFacts, order_steps, run_steps, run_steps_on_content
from baseline.issues.issues import Issues

# CONSTANTS ---------------------------------------------------------------- #

FACTS = TextFacts("procedure close-till", "one", "procedures", "close-till")

# HELPERS ---------------------------------------------------------------- #


def appending(mark: str):
    """Build a step that appends a mark to the text."""

    def step(text, facts, issues):
        """Append the mark."""
        return text + mark

    return step


def failing(text, facts, issues):
    """Fail on every text."""
    raise RuntimeError("broken")


def wordless(text, facts, issues):
    """Give no text."""
    return None


# CORE - STEPS TESTS ---------------------------------------------------------------- #


class OrderStepsTest(unittest.TestCase):
    def test_stages_run_in_their_fixed_order_and_steps_in_load_order_inside_a_stage(self) -> None:
        stated = [
            ("one", STAGE_REMOVE_MARKERS, appending("R1")),
            ("one", STAGE_FILL, appending("F1")),
            ("two", STAGE_AMEND, appending("A2")),
            ("two", STAGE_FILL, appending("F2")),
            ("three", STAGE_AMEND, appending("A3")),
        ]
        steps = order_steps(stated, Issues())
        self.assertEqual(run_steps(steps, "", FACTS, Issues()), "A2A3F1F2R1")

    def test_an_unknown_stage_is_an_issue_and_its_step_is_left_out(self) -> None:
        issues = Issues()
        steps = order_steps([("one", "polish", appending("P")), ("one", STAGE_FILL, appending("F"))], issues)
        self.assertEqual([step.stage for step in steps], [STAGE_FILL])
        self.assertEqual([issue.source for issue in issues], ["module one"])
        self.assertIn("polish", next(iter(issues)).message)


class RunStepsTest(unittest.TestCase):
    def test_a_step_receives_the_facts_of_its_text(self) -> None:
        seen = []
        steps = order_steps([("one", STAGE_FILL, lambda text, facts, issues: seen.append(facts) or text)], Issues())
        run_steps(steps, "text", FACTS, Issues())
        self.assertEqual(seen, [FACTS])

    def test_a_step_that_fails_or_gives_no_text_is_an_issue_and_keeps_the_text(self) -> None:
        issues = Issues()
        steps = order_steps([("one", STAGE_AMEND, failing), ("one", STAGE_FILL, wordless), ("two", STAGE_FILL, appending("!"))], issues)
        self.assertEqual(run_steps(steps, "text", FACTS, issues), "text!")
        self.assertEqual([issue.source for issue in issues], [FACTS.source, FACTS.source])

    def test_steps_run_on_every_text_of_gathered_content(self) -> None:
        content = {"stones": [Entry("alpha", "one", {"body": "a", "list": ["b", 3], "group": {"c": "d"}})]}
        steps = order_steps([("one", STAGE_FILL, appending("+"))], Issues())
        prepared = run_steps_on_content(steps, content, None, Issues())
        self.assertEqual(prepared["stones"][0].fields, {"body": "a+", "list": ["b+", 3], "group": {"c": "d+"}})
        self.assertEqual(content["stones"][0].fields["body"], "a")


if __name__ == "__main__":
    unittest.main()
