"""Tests of the content steps: their order by stage and load order, and their run on a text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import unittest

from baseline.content.entry import Entry
from baseline.content.steps import DOCUMENTS_FIELD, STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS, TextFacts, document_text_name, order_steps, run_steps, run_steps_on_content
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
        prepared = run_steps_on_content(steps, content, None, {}, Issues())
        self.assertEqual(prepared["stones"][0].fields, {"body": "a+", "list": ["b+", 3], "group": {"c": "d+"}})
        self.assertEqual(content["stones"][0].fields["body"], "a")

    def test_each_text_sees_only_a_copy_of_the_settings_of_its_own_module(self) -> None:
        settings = {"one": {"shelf": {"height": 1}}, "two": {"shelf": {"height": 2}}}
        before = copy.deepcopy(settings)
        content = {"stones": [Entry("alpha", "one", {"body": "a"}), Entry("beta", "two", {"body": "b"})]}
        seen = []

        def seeing(text, facts, issues):
            """Record the module and the settings the step sees, then change them."""
            seen.append((facts.module, copy.deepcopy(facts.settings)))
            facts.settings["shelf"]["height"] = 0
            return text

        steps = order_steps([("one", STAGE_FILL, seeing)], Issues())
        run_steps_on_content(steps, content, None, settings, Issues())
        self.assertEqual(seen, [("one", before["one"]), ("two", before["two"])])
        self.assertEqual(settings, before)

    def test_a_text_of_a_module_with_no_settings_sees_an_empty_object(self) -> None:
        seen = []
        steps = order_steps([("one", STAGE_FILL, lambda text, facts, issues: seen.append(facts.settings) or text)], Issues())
        run_steps_on_content(steps, {"stones": [Entry("gamma", "three", {"body": "c"})]}, None, {}, Issues())
        self.assertEqual(seen, [{}])

    def test_each_text_of_an_entry_s_documents_is_named_by_the_entry_and_the_document(self) -> None:
        steps = order_steps([("one", STAGE_FILL, lambda text, facts, issues: f"{text}@{facts.name}")], Issues())
        content = {"stones": [Entry("alpha", "one", {"body": "a", DOCUMENTS_FIELD: {"start": "s", "notes": ["n"]}}), Entry("beta", "one", {DOCUMENTS_FIELD: ["x"]})]}
        prepared = run_steps_on_content(steps, content, None, {}, Issues())
        self.assertEqual(
            prepared["stones"][0].fields,
            {"body": "a@alpha", DOCUMENTS_FIELD: {"start": "s@" + document_text_name("alpha", "start"), "notes": ["n@" + document_text_name("alpha", "notes")]}},
        )
        self.assertEqual(prepared["stones"][1].fields, {DOCUMENTS_FIELD: ["x@beta"]})
        self.assertNotEqual(document_text_name("alpha", "start"), "alpha")
        self.assertEqual(document_text_name("alpha", "start"), "alpha--start")
        self.assertEqual(content["stones"][0].fields[DOCUMENTS_FIELD]["start"], "s")


if __name__ == "__main__":
    unittest.main()
