"""Tests of reading the handed skills and pieces of the always-on text, of the one skill that each name gives, and of running the content steps on both."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest

from baseline.features.content.collect import (
    AlwaysOnPiece,
    SessionTexts,
    Skill,
    collect_skills,
    ordered_always_on,
    prepare_always_on,
    prepare_skill,
    read_always_on_pieces,
    read_skills,
)
from baseline.features.content.steps import STAGE_FILL, ContentStep, StepRun
from baseline.features.issues.issues import Issues
from lib.forms.always_on_text import build_always_on_text
from lib.forms.skill import TRIGGERED_BY_VALUES, build_skill
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

FIRST_FOLDER = os.path.abspath("/engine/modules/first")
ABSENT_FOLDER = os.path.abspath("/engine/modules/absent")

# HELPERS ---------------------------------------------------------------- #


def skill(name: str, module: str, content_type: str = "skills") -> Skill:
    """Build a skill with only what collecting reads."""
    return Skill(name, module, "Do it.", "Steps.", content_type=content_type)


# CORE - COLLECT TESTS ---------------------------------------------------------------- #


class ReadTest(unittest.TestCase):
    def test_a_handed_skill_keeps_each_field(self) -> None:
        keys = {"brandx": {"model": "small"}}
        folder = os.path.abspath("/m/wrap")
        value = build_skill("wrap", "Wrap up.", "Steps.", input_hint="the notes", filetypes=["*.py"], brand_keys=keys, text_name="day--README", content_type="flows", folder=folder, kind="main")
        issues = Issues()
        read = read_skills([(value, "one")], ["one"], issues)
        self.assertEqual(read, [Skill("wrap", "one", "Wrap up.", "Steps.", content_type="flows", input="the notes", filetypes=("*.py",), brand_keys=keys, text_name="day--README", folder=folder, kind="main")])
        self.assertEqual(len(issues), 0)

    def test_each_value_of_triggered_by_reaches_the_skill(self) -> None:
        handed = [(build_skill("wrap", "Wrap up.", "", triggered_by=value), "one") for value in TRIGGERED_BY_VALUES]
        self.assertEqual([item.triggered_by for item in read_skills(handed, ["one"], Issues())], list(TRIGGERED_BY_VALUES))

    def test_a_wrong_value_is_an_issue_and_the_right_ones_are_kept(self) -> None:
        issues = Issues()
        self.assertEqual(len(read_skills([(build_skill("wrap", "", ""), "one"), (build_skill("tidy", "Tidy.", ""), "two")], ["one", "two"], issues)), 1)
        self.assertEqual(read_always_on_pieces([({"text": "Hi."}, "one"), (build_always_on_text("Hi.", 3, "notes"), "two")], ["one", "two"], issues), [AlwaysOnPiece("two", "Hi.", 3, "notes")])
        self.assertEqual([issue.source for issue in issues], ["module one", "module one"])

    def test_a_handed_text_is_the_item_of_the_loaded_module_that_brought_it(self) -> None:
        issues, first = Issues(), path_key(FIRST_FOLDER)
        handed = [(build_skill("wrap", "Wrap up.", "", module_folder=FIRST_FOLDER), "handler"), (build_skill("lost", "Lost.", "", module_folder=ABSENT_FOLDER), "handler")]
        self.assertEqual([(item.name, item.module) for item in read_skills(handed, [first, "handler"], issues)], [("wrap", first)])
        self.assertEqual([(issue.source, ABSENT_FOLDER in issue.message) for issue in issues], [("module handler", True)])


class OneSkillPerNameTest(unittest.TestCase):
    order = ["first", "second", "third"]

    def test_the_later_module_wins_in_whatever_order_they_were_handed(self) -> None:
        issues = Issues()
        handed = [skill("wrap", "second"), skill("tidy", "second"), skill("wrap", "first"), skill("tidy", "third"), skill("open", "first")]
        kept, replaced = collect_skills(handed, self.order, issues)
        self.assertEqual({name: item.module for name, item in kept.items()}, {"wrap": "second", "tidy": "third", "open": "first"})
        self.assertEqual(replaced, [handed[2], handed[1]])
        self.assertEqual(len(issues), 0)

    def test_two_skills_of_one_name_from_one_module_or_of_two_content_types_are_an_issue_too(self) -> None:
        for handed in ([skill("wrap", "first"), skill("wrap", "first")], [skill("wrap", "first"), skill("wrap", "second", "flows")]):
            with self.subTest(handed=handed):
                issues = Issues()
                kept, replaced = collect_skills(handed, self.order, issues)
                self.assertIs(kept["wrap"], handed[1])
                self.assertEqual(len(replaced), 1)
                self.assertEqual([issue.source for issue in issues], ["module first skills/wrap"])

    def test_two_flow_skills_of_one_name_with_two_text_names_are_an_issue_and_a_replacement_of_one_is_none(self) -> None:
        own = Skill("a-b-c", "first", "Do it.", "Steps.", content_type="flows", text_name="a--b-c")
        for later, count in ((Skill("a-b-c", "second", "Do it.", "Steps.", content_type="flows", text_name="a-b--c"), 1), (Skill("a-b-c", "second", "Do it.", "Steps.", content_type="flows", text_name="a--b-c"), 0)):
            with self.subTest(later=later.text_name):
                issues = Issues()
                kept, _replaced = collect_skills([own, later], self.order, issues)
                self.assertIs(kept["a-b-c"], later)
                self.assertEqual(len(issues), count)


class AlwaysOnTest(unittest.TestCase):
    def test_pieces_join_by_place_then_load_order_with_empty_ones_left_out(self) -> None:
        pieces = [AlwaysOnPiece("one", "Late.\n", 20), AlwaysOnPiece("two", "  ", 5), AlwaysOnPiece("three", "First of ten.", 10), AlwaysOnPiece("four", "Second of ten.", 10)]
        ordered = tuple(ordered_always_on(pieces))
        self.assertEqual([piece.module for piece in ordered], ["three", "four", "one"])
        self.assertEqual(SessionTexts({}, ordered, {}).always_on, "First of ten.\n\nSecond of ten.\n\nLate.")


class PrepareTest(unittest.TestCase):
    def test_the_steps_know_each_text_by_its_module_its_type_its_name_and_its_folder(self) -> None:
        naming = ContentStep("one", "naming", lambda text, facts, issues: f"{facts.module} {facts.text_type} {facts.name} {facts.folder}", STAGE_FILL)
        run = StepRun([naming], Issues())
        flow = prepare_skill(Skill("flow-day", "one", "D", "B", content_type="flows", text_name="day--README", folder="/m/day"), run)
        self.assertEqual((flow.description, flow.body), ("one flows day--README /m/day",) * 2)
        self.assertEqual(prepare_skill(skill("tidy", "two"), run).body, "two skills tidy None")
        self.assertEqual(prepare_always_on(AlwaysOnPiece("two", "T", 1, "notes"), run).text, "two always_on notes None")
        self.assertEqual(prepare_always_on(AlwaysOnPiece("two", "T", 1), run).text, "two always_on always_on None")


if __name__ == "__main__":
    unittest.main()
