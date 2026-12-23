"""Tests of the budgets of loads: the limit of each part, the soft and the hard cap, the exemption of a skill's body, and the always-on total of each file."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wired_folder.writer import MeasuredLoad

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
CUT_PERCENT = 30
HARD_CAP = 8_000
LIMITS = {
    "general": {"always_on_total": 100, "description": 10, "body": 50, "exempt_skills": ["close-till"]},
    "notes": {"body": 80},
}

# VARIABLES ---------------------------------------------------------------- #

limits = wiring_file(MODULE_FOLDER, "budgets", "shared", "limits")

# CORE - TESTS ---------------------------------------------------------------- #


class JudgeLoadTest(unittest.TestCase):
    def test_a_content_type_limit_wins_over_the_general_one_for_its_part_only(self) -> None:
        body = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "body", 60), LIMITS, HARD_CAP)
        description = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "description", 11), LIMITS, HARD_CAP)
        self.assertEqual((body["limit"], body["over"]), (LIMITS["notes"]["body"], False))
        self.assertEqual((description["limit"], description["over"]), (LIMITS["general"]["description"], True))

    def test_a_piece_of_always_on_text_has_no_limit_unless_its_content_type_sets_one(self) -> None:
        judged = limits.judge_load(MeasuredLoad("main.md", "m", "rules", "always_on", 10_000), LIMITS, HARD_CAP)
        self.assertEqual((judged["limit"], judged["over"]), (None, False))

    def test_a_content_type_limits_its_own_pieces_and_a_limit_of_zero_is_none(self) -> None:
        limited = {**LIMITS, "notes": {"always_on": 5, "body": 0}}
        piece = limits.judge_load(MeasuredLoad("main.md", "m", "notes", "always_on", 6), limited, HARD_CAP)
        self.assertEqual((piece["limit"], piece["over"]), (limited["notes"]["always_on"], True))
        body = limits.judge_load(MeasuredLoad("a.md", "m", "notes", "body", 1_000), limited, HARD_CAP)
        self.assertEqual((body["limit"], body["over"]), (None, False))
        none = {**LIMITS, "general": {**LIMITS["general"], "body": 0, "always_on_total": 0}}
        self.assertIsNone(limits.judge_load(MeasuredLoad("a.md", "m", "rules", "body", 1_000), none, HARD_CAP)["limit"])
        [total] = limits.judge_always_on_totals([MeasuredLoad("main.md", "a", "rules", "always_on", 1_000)], none, HARD_CAP)
        self.assertEqual((total["limit"], total["over"]), (None, False))

    def test_the_body_of_an_exempt_skill_is_never_over_by_its_name_while_its_description_is_judged(self) -> None:
        body = limits.judge_load(MeasuredLoad("any/file.md", "m", "skills", "body", 1_000, "close-till"), LIMITS, HARD_CAP)
        self.assertEqual((body["exempt"], body["over"]), (True, False))
        description = limits.judge_load(MeasuredLoad("any/file.md", "m", "skills", "description", 1_000, "close-till"), LIMITS, HARD_CAP)
        self.assertEqual((description["exempt"], description["over"]), (False, True))

    def test_a_body_whose_path_names_an_exempt_skill_without_its_name_is_judged(self) -> None:
        for load in (MeasuredLoad("commands/close-till.md", "m", "skills", "body", 1_000), MeasuredLoad("notes/a.md", "m", "notes", "body", 1_000, "open-till")):
            with self.subTest(load=load):
                self.assertTrue(limits.judge_load(load, LIMITS, HARD_CAP)["over"])

    def test_a_load_near_its_cap_is_not_over_and_one_above_it_is(self) -> None:
        limit = LIMITS["general"]["body"] * 100
        limited = {**LIMITS, "general": {**LIMITS["general"], "body": limit}}
        for size, over in ((limit * 95 // 100, False), (limit, False), (limit + 1, True)):
            with self.subTest(size=size):
                self.assertEqual(limits.judge_load(MeasuredLoad("a.md", "m", "rules", "body", size), limited, HARD_CAP)["over"], over)

    def test_a_body_over_both_caps_gets_the_hard_warning_alone(self) -> None:
        judged = limits.judge_load(MeasuredLoad("a.md", "m", "rules", "body", HARD_CAP + 1), LIMITS, HARD_CAP)
        warning = limits.over_text(judged, "the shop", CUT_PERCENT)
        self.assertIn("hard cap", warning)
        self.assertNotIn("soft cap", warning)

    def test_an_exempt_skill_is_judged_by_the_hard_cap_only(self) -> None:
        under = limits.judge_load(MeasuredLoad("a.md", "m", "skills", "body", HARD_CAP, "close-till"), LIMITS, HARD_CAP)
        over = limits.judge_load(MeasuredLoad("a.md", "m", "skills", "body", HARD_CAP + 1, "close-till"), LIMITS, HARD_CAP)
        self.assertIsNone(limits.over_text(under, "the shop", CUT_PERCENT))
        self.assertIn("hard cap", limits.over_text(over, "the shop", CUT_PERCENT))

    def test_a_description_has_no_hard_cap(self) -> None:
        judged = limits.judge_load(MeasuredLoad("a.md", "m", "notes", "description", HARD_CAP + 1), LIMITS, HARD_CAP)
        self.assertNotIn("hard cap", limits.over_text(judged, "the shop", CUT_PERCENT))


class LowerToHardCapTest(unittest.TestCase):
    def test_only_a_size_of_a_load_above_the_hard_cap_is_lowered_with_one_problem_each(self) -> None:
        stated = {
            "general": {**LIMITS["general"], "body": HARD_CAP + 2000},
            "notes": {"body": HARD_CAP + 1, "description": HARD_CAP},
            "audits": {"pack": HARD_CAP * 2},
        }
        lowered, problems = limits.lower_to_hard_cap(stated, HARD_CAP)
        self.assertEqual(lowered["general"], {**LIMITS["general"], "body": HARD_CAP})
        self.assertEqual(lowered["notes"], {"body": HARD_CAP, "description": HARD_CAP})
        self.assertEqual(lowered["audits"], stated["audits"])
        self.assertEqual(len(problems), 2)
        for text in ("general.body", str(HARD_CAP + 2000), str(HARD_CAP)):
            self.assertIn(text, problems[0])
        self.assertIn("notes.body", problems[1])

    def test_with_no_hard_cap_no_limit_is_lowered_and_no_load_is_judged_by_it(self) -> None:
        self.assertEqual(limits.lower_to_hard_cap(LIMITS, 0), (LIMITS, []))
        judged = limits.judge_load(MeasuredLoad("a.md", "m", "skills", "body", HARD_CAP, "close-till"), LIMITS, 0)
        self.assertEqual((judged["hard_limit"], judged["over"]), (None, False))


class AlwaysOnTotalsTest(unittest.TestCase):
    def test_the_pieces_of_one_file_are_summed_and_judged_by_the_general_limit(self) -> None:
        half = LIMITS["general"]["always_on_total"] // 2 + 1
        loads = [
            MeasuredLoad("main.md", "a", "rules", "always_on", half),
            MeasuredLoad("other.md", "a", "rules", "always_on", half),
            MeasuredLoad("main.md", "b", "notes", "always_on", half),
            MeasuredLoad("main.md", "b", "notes", "body", half),
        ]
        totals = limits.judge_always_on_totals(loads, LIMITS, HARD_CAP)
        self.assertEqual([(total["path"], total["chars"], total["over"]) for total in totals], [("main.md", 2 * half, True), ("other.md", half, False)])

    def test_a_total_over_both_caps_gets_the_hard_warning_alone(self) -> None:
        [total] = limits.judge_always_on_totals([MeasuredLoad("main.md", "a", "rules", "always_on", HARD_CAP + 1)], LIMITS, HARD_CAP)
        warning = limits.total_over_text(total, CUT_PERCENT)
        self.assertIn("hard cap", warning)
        self.assertNotIn("soft cap", warning)


if __name__ == "__main__":
    unittest.main()
