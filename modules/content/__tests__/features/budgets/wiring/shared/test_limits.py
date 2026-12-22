"""Tests of the budgets of loads: the checks of the options, the limit of each part, the exemption of a skill's body, and the always-on total of each file."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wired_folder.writer import MeasuredLoad
from lib.options.settings_file import check_options
from lib.options.headroom import with_headroom

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
OPTIONS = {
    "load_limits": {"always_on_chars": 100, "description_chars": 10, "body_chars": 50},
    "content_type_limits": {"notes": {"body_chars": 80}},
    "headroom_percent": 0,
    "exempt_skills": ["close-till"],
}
# The options a wrong one takes, which differ from OPTIONS in each value.
DEFAULTS = {
    "load_limits": {"always_on_chars": 1000, "description_chars": 100, "body_chars": 500},
    "content_type_limits": {},
    "headroom_percent": 10,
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
            "headroom_percent": [100, 5.5, None],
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

    def test_a_content_type_with_its_own_limit_still_judges_after_a_wrong_headroom(self) -> None:
        checked = check_limits({**OPTIONS, "headroom_percent": None}, DEFAULTS)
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

    def test_the_headroom_lowers_the_size_that_is_reported(self) -> None:
        limit = OPTIONS["load_limits"]["description_chars"]
        load = MeasuredLoad("a.md", "m", "notes", "description", limit - 1)
        self.assertFalse(limits.judge_load(load, OPTIONS)["over"])
        self.assertTrue(limits.judge_load(load, {**OPTIONS, "headroom_percent": 50})["over"])

    def test_a_load_is_over_from_one_above_its_limit_less_the_headroom(self) -> None:
        limit = OPTIONS["load_limits"]["description_chars"]
        options = {**OPTIONS, "headroom_percent": 10}
        lowered = with_headroom(limit, 10)
        self.assertFalse(limits.judge_load(MeasuredLoad("a.md", "m", "notes", "description", lowered), options)["over"])
        self.assertTrue(limits.judge_load(MeasuredLoad("a.md", "m", "notes", "description", lowered + 1), options)["over"])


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

    def test_with_no_general_always_on_limit_no_total_is_judged(self) -> None:
        options = {**OPTIONS, "load_limits": {"description_chars": 10, "body_chars": 50}}
        self.assertEqual(limits.judge_always_on_totals([MeasuredLoad("main.md", "a", "rules", "always_on", 10_000)], options), [])


if __name__ == "__main__":
    unittest.main()
