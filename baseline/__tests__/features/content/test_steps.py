"""Tests of the content steps: their order, their run on a text, and their run on the texts of an entry's fields."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
import unittest

from baseline.features.content.entry import Entry
from baseline.features.content.steps import STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS, STAGES, ContentStep, StepRun, ordered_steps
from baseline.features.issues.issues import Issues
from lib.documents.item import DOCUMENTS_FIELD, SHARED_FIELD, SHARED_FOLDER, SKILLS_FIELD

# HELPERS ---------------------------------------------------------------- #


def step(function, module: str = "one") -> ContentStep:
    """Build a step of a module."""
    return ContentStep(module, "a-step", function, STAGE_FILL)


def appending(mark: str) -> ContentStep:
    """Build a step that appends a mark to the text."""
    return step(lambda text, facts, issues: text + mark)


def failing(text, facts, issues):
    """Fail on every text."""
    raise RuntimeError("broken")


# CORE - STEPS TESTS ---------------------------------------------------------------- #


class StepsTest(unittest.TestCase):
    def test_each_stage_runs_the_step_of_the_baseline_and_then_those_of_modules_in_load_order(self) -> None:
        stated = [ContentStep(module, f"{module}-{stage}", failing, stage) for module in ("one", "two") for stage in reversed(STAGES)]
        steps = ordered_steps(failing, stated)
        self.assertEqual([step.stage for step in steps], [stage for stage in (STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS) for _step in range(3)])
        for place, (stage, own) in enumerate(zip(STAGES, (failing.__name__, "fill_placeholders", "remove_markers"))):
            self.assertEqual([step.name for step in steps[3 * place : 3 * place + 3]], [own, f"one-{stage}", f"two-{stage}"])

    def test_a_step_without_a_stage_runs_between_the_filling_and_the_removal_of_markers(self) -> None:
        steps = ordered_steps(failing, [appending("A")])
        self.assertEqual([step.name for step in steps], [failing.__name__, "fill_placeholders", "a-step", "remove_markers"])

    def test_each_step_works_on_what_the_one_before_gave(self) -> None:
        run = StepRun([appending("A"), appending("B")], Issues())
        self.assertEqual(run.on_text("", run.facts("one", "stones", "alpha")), "AB")

    def test_a_step_that_fails_or_gives_no_text_is_an_issue_and_keeps_the_text(self) -> None:
        issues = Issues()
        run = StepRun([step(failing), step(lambda text, facts, issues: None), appending("!")], issues)
        facts = run.facts("one", "stones", "alpha")
        self.assertEqual(run.on_text("text", facts), "text!")
        self.assertEqual([issue.source for issue in issues], [facts.source, facts.source])

    def test_steps_run_on_every_text_of_gathered_content_but_the_amendments(self) -> None:
        content = {"stones": [Entry("alpha", "one", {"body": "a", "list": ["b", 3], "group": {"c": "d"}}, "/m/alpha")], "amendments": [Entry("beta", "one", {"body": "a"})]}
        stepped = StepRun([appending("+")], Issues()).on_content(content)
        self.assertEqual(stepped["amendments"], content["amendments"])
        prepared = stepped["stones"][0]
        self.assertEqual((prepared.fields, prepared.folder), ({"body": "a+", "list": ["b+", 3], "group": {"c": "d+"}}, "/m/alpha"))
        self.assertEqual(content["stones"][0].fields["body"], "a")

    def test_a_skill_that_is_no_object_is_stepped_as_any_field(self) -> None:
        content = {"stones": [Entry("alpha", "one", {SKILLS_FIELD: {"a": "text"}})]}
        stepped = StepRun([appending("+")], Issues()).on_content(content)
        self.assertEqual(stepped["stones"][0].fields, {SKILLS_FIELD: {"a": "text+"}})

    def test_each_text_sees_only_a_copy_of_the_settings_of_its_own_module(self) -> None:
        settings = {"one": {"shelf": {"height": 1}}, "two": {"shelf": {"height": 2}}}
        before = copy.deepcopy(settings)
        seen = []

        def seeing(text, facts, issues):
            """Record the module and the settings the step sees, then change them."""
            seen.append((facts.module, copy.deepcopy(facts.settings)))
            facts.settings["shelf"] = 0
            return text

        content = {"stones": [Entry("alpha", "one", {"body": "a"}), Entry("beta", "two", {"body": "b"}), Entry("gamma", "three", {"body": "c"})]}
        StepRun([step(seeing)], Issues(), settings).on_content(content)
        self.assertEqual(seen, [("one", before["one"]), ("two", before["two"]), ("three", {})])
        self.assertEqual(settings, before)

    def test_each_document_and_skill_of_an_item_is_named_after_it_and_a_skill_has_a_folder_of_its_own(self) -> None:
        naming = step(lambda text, facts, issues: f"{facts.name} in {facts.folder}")
        inner = os.path.join("/m/alpha", SKILLS_FIELD, "cut")
        fields = {"body": "", DOCUMENTS_FIELD: {"start": ""}, SKILLS_FIELD: {"cut": {"body": "", DOCUMENTS_FIELD: {"saw": ""}}}}
        prepared = StepRun([naming], Issues()).on_content({"stones": [Entry("alpha", "one", fields, "/m/alpha")]})["stones"][0].fields
        self.assertEqual(
            prepared,
            {
                "body": "alpha in /m/alpha",
                DOCUMENTS_FIELD: {"start": "alpha--start in /m/alpha"},
                SKILLS_FIELD: {"cut": {"body": f"alpha--cut in {inner}", DOCUMENTS_FIELD: {"saw": f"alpha--cut--saw in {inner}"}}},
            },
        )

    def test_a_shared_document_is_named_after_its_folder_beside_the_item(self) -> None:
        naming = step(lambda text, facts, issues: f"{facts.name} in {facts.folder}")
        fields = {SHARED_FIELD: {"saw": ""}}
        prepared = StepRun([naming], Issues()).on_content({"stones": [Entry("alpha", "one", fields, "/m/alpha")]})["stones"][0].fields
        self.assertEqual(prepared, {SHARED_FIELD: {"saw": f"{SHARED_FOLDER}--saw in {os.path.join('/m', SHARED_FOLDER)}"}})


if __name__ == "__main__":
    unittest.main()
