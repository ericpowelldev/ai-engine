"""Tests of the budgets of loads: the checks of the options, the limit of each part, the soft and the hard cap, the exemption of a skill's body, and the always-on total of each file."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wired_folder.writer import MeasuredLoad
from lib.options.caps import HARD_CAP
from lib.options.settings_file import check_options

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
CUT_PERCENT = 30
OPTIONS = {
    "load_limits": {"always_on_chars": 100, "description_chars": 10, "body_chars": 50},
    "content_type_limits": {"notes": {"body_chars": 80}},
    "exempt_skills": ["close-till"],
}
# The options a wrong one takes, which differ from OPTIONS in each value.
DEFAULTS = {
    "load_limits": {"always_on_chars": 1000, "description_chars": 100, "body_chars": 500},
    "content_type_limits": {},
    "exempt_skills": [],
}

# VARIABLES ---------------------------------------------------------------- #

limits = wiring_file(MODULE_FOLDER, "budgets", "shared", "limits")

# HELPERS ---------------------------------------------------------------- #


def check_limits(options: dict, defaults: dict):
    """Check options by the module's checks of its budgets."""
    return check_options(options, limits.OPTION_CHECKS, defaults)


# CORE - TESTS ---------------------------------------------------------------- #


class CheckedOptionsTest(unittest.TestCase):
    def test_options_of_the_right_form_have_no_problem(self) -> None:
        checked = check_limits(OPTIONS, DEFAULTS)
        self.assertEqual((checked.values, checked.problems), (OPTIONS, []))

    def test_each_wrong_option_takes_its_whole_default_with_one_problem(self) -> None:
        cases = {
            "load_limits": [{"always_on_chars": 100, "body_chars": 50}, {**OPTIONS["load_limits"], "title_chars": 5}, "wrong"],
            "content_type_limits": [{"notes": {"body_chars": 0}}, {"notes": "wrong"}, []],
            "exempt_skills": [["close-till", 3], ["close-till", ""], "close-till"],
        }
        for name, values in cases.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    checked = check_limits({**OPTIONS, name: value}, DEFAULTS)
                    self.assertEqual(len(checked.problems), 1)
                    self.assertIn(name, checked.problems[0])
                    self.assertEqual(checked.values, {**OPTIONS, name: DEFAULTS[name]})

    def test_a_missing_option_takes_its_default_with_one_problem(self) -> None:
        options = {key: value for key, value in OPTIONS.items() if key != "exempt_skills"}
        checked = check_limits(options, DEFAULTS)
        self.assertEqual(len(checked.problems), 1)
        self.assertIn("exempt_skills", checked.problems[0])
        self.assertEqual(checked.values["exempt_skills"], DEFAULTS["exempt_skills"])

    def test_a_content_type_with_its_own_limit_still_judges_after_a_wrong_option(self) -> None:
        checked = check_limits({**OPTIONS, "exempt_skills": None}, DEFAULTS)
        body = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "body", 60), checked.values)
        self.assertEqual(body["limit"], OPTIONS["content_type_limits"]["notes"]["body_chars"])


class JudgeLoadTest(unittest.TestCase):
    def test_a_content_type_limit_wins_over_the_general_one_for_its_part_only(self) -> None:
        body = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "body", 60), OPTIONS)
        description = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "description", 11), OPTIONS)
        self.assertEqual((body["limit"], body["over"]), (OPTIONS["content_type_limits"]["notes"]["body_chars"], False))
        self.assertEqual((description["limit"], description["over"]), (OPTIONS["load_limits"]["description_chars"], True))

    def test_a_piece_of_always_on_text_has_no_limit_unless_its_content_type_sets_one(self) -> None:
        judged = limits.judge_load(MeasuredLoad("main.md", "m", "rules", "always_on", 10_000), OPTIONS)
        self.assertEqual((judged["limit"], judged["over"]), (None, False))

    def test_the_body_of_an_exempt_skill_is_never_over_by_its_name_while_its_description_is_judged(self) -> None:
        body = limits.judge_load(MeasuredLoad("any/file.md", "m", "skills", "body", 1_000, "close-till"), OPTIONS)
        self.assertEqual((body["exempt"], body["over"]), (True, False))
        description = limits.judge_load(MeasuredLoad("any/file.md", "m", "skills", "description", 1_000, "close-till"), OPTIONS)
        self.assertEqual((description["exempt"], description["over"]), (False, True))

    def test_a_body_whose_path_names_an_exempt_skill_without_its_name_is_judged(self) -> None:
        for load in (MeasuredLoad("commands/close-till.md", "m", "skills", "body", 1_000), MeasuredLoad("notes/a.md", "m", "notes", "body", 1_000, "open-till")):
            with self.subTest(load=load):
                self.assertTrue(limits.judge_load(load, OPTIONS)["over"])

    def test_a_load_near_its_cap_is_not_over_and_one_above_it_is(self) -> None:
        limit = OPTIONS["load_limits"]["body_chars"] * 100
        options = {**OPTIONS, "load_limits": {**OPTIONS["load_limits"], "body_chars": limit}}
        for size, over in ((limit * 95 // 100, False), (limit, False), (limit + 1, True)):
            with self.subTest(size=size):
                self.assertEqual(limits.judge_load(MeasuredLoad("a.md", "m", "rules", "body", size), options)["over"], over)

    def test_a_body_over_both_caps_gets_the_hard_warning_alone(self) -> None:
        judged = limits.judge_load(MeasuredLoad("a.md", "m", "rules", "body", HARD_CAP + 1), OPTIONS)
        warning = limits.over_text(judged, "the shop", CUT_PERCENT)
        self.assertIn("hard cap", warning)
        self.assertNotIn("soft cap", warning)

    def test_an_exempt_skill_is_judged_by_the_hard_cap_only(self) -> None:
        under = limits.judge_load(MeasuredLoad("a.md", "m", "skills", "body", HARD_CAP, "close-till"), OPTIONS)
        over = limits.judge_load(MeasuredLoad("a.md", "m", "skills", "body", HARD_CAP + 1, "close-till"), OPTIONS)
        self.assertIsNone(limits.over_text(under, "the shop", CUT_PERCENT))
        self.assertIn("hard cap", limits.over_text(over, "the shop", CUT_PERCENT))

    def test_a_description_has_no_hard_cap(self) -> None:
        judged = limits.judge_load(MeasuredLoad("a.md", "m", "notes", "description", HARD_CAP + 1), OPTIONS)
        self.assertNotIn("hard cap", limits.over_text(judged, "the shop", CUT_PERCENT))


class LowerToHardCapTest(unittest.TestCase):
    def test_only_a_limit_above_the_hard_cap_is_lowered_with_one_problem_each(self) -> None:
        options = {
            **OPTIONS,
            "load_limits": {**OPTIONS["load_limits"], "body_chars": HARD_CAP + 2000},
            "content_type_limits": {"notes": {"body_chars": HARD_CAP + 1, "description_chars": HARD_CAP}},
        }
        lowered, problems = limits.lower_to_hard_cap(options)
        self.assertEqual(lowered["load_limits"], {**OPTIONS["load_limits"], "body_chars": HARD_CAP})
        self.assertEqual(lowered["content_type_limits"], {"notes": {"body_chars": HARD_CAP, "description_chars": HARD_CAP}})
        self.assertEqual(len(problems), 2)
        for text in ("budgets.load_limits.body_chars", str(HARD_CAP + 2000), str(HARD_CAP)):
            self.assertIn(text, problems[0])
        self.assertIn("budgets.content_type_limits.notes.body_chars", problems[1])


class AlwaysOnTotalsTest(unittest.TestCase):
    def test_the_pieces_of_one_file_are_summed_and_judged_by_the_general_limit(self) -> None:
        half = OPTIONS["load_limits"]["always_on_chars"] // 2 + 1
        loads = [
            MeasuredLoad("main.md", "a", "rules", "always_on", half),
            MeasuredLoad("other.md", "a", "rules", "always_on", half),
            MeasuredLoad("main.md", "b", "notes", "always_on", half),
            MeasuredLoad("main.md", "b", "notes", "body", half),
        ]
        totals = limits.judge_always_on_totals(loads, OPTIONS)
        self.assertEqual([(total["path"], total["chars"], total["over"]) for total in totals], [("main.md", 2 * half, True), ("other.md", half, False)])

    def test_a_total_over_both_caps_gets_the_hard_warning_alone(self) -> None:
        [total] = limits.judge_always_on_totals([MeasuredLoad("main.md", "a", "rules", "always_on", HARD_CAP + 1)], OPTIONS)
        warning = limits.total_over_text(total, CUT_PERCENT)
        self.assertIn("hard cap", warning)
        self.assertNotIn("soft cap", warning)


if __name__ == "__main__":
    unittest.main()
