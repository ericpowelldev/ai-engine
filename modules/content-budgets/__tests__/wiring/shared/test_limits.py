"""Tests of the budgets of loads: the checks of the options, the limit of each part, the exemption of a procedure's body, and the always-on total of each file."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import sys
import unittest
from pathlib import Path

from baseline.wired_folder.writer import MeasuredLoad

# CONSTANTS ---------------------------------------------------------------- #

LIMITS_FILE = Path(__file__).resolve().parents[3] / "wiring" / "shared" / "limits.py"
OPTIONS = {
    "load_limits": {"always_on_chars": 100, "description_chars": 10, "body_chars": 50},
    "content_type_limits": {"notes": {"body_chars": 80}},
    "headroom_percent": 0,
    "exempt_procedures": ["close-till"],
}

# HELPERS ---------------------------------------------------------------- #


def load_limits():
    """Import the limits file by its path, writing no bytecode beside it."""
    spec = importlib.util.spec_from_file_location("content_budgets_limits", LIMITS_FILE)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

limits = load_limits()

# CORE - TESTS ---------------------------------------------------------------- #


class OptionProblemsTest(unittest.TestCase):
    def test_usable_options_have_no_problem(self) -> None:
        self.assertEqual(limits.option_problems(OPTIONS), [])

    def test_a_missing_general_limit_an_unknown_key_and_a_wrong_content_type_limit_are_each_a_problem(self) -> None:
        options = {
            **OPTIONS,
            "load_limits": {"always_on_chars": 100, "body_chars": 50, "title_chars": 5},
            "content_type_limits": {"notes": {"body_chars": 0}},
        }
        problems = limits.option_problems(options)
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("description_chars" in problem for problem in problems))
        self.assertTrue(any("title_chars" in problem for problem in problems))
        self.assertTrue(any("content_type_limits.notes.body_chars" in problem for problem in problems))

    def test_a_missing_option_is_a_problem(self) -> None:
        options = {key: value for key, value in OPTIONS.items() if key != "exempt_procedures"}
        self.assertEqual(limits.option_problems(options), ["exempt_procedures is missing"])


class JudgeLoadTest(unittest.TestCase):
    def test_a_content_type_limit_wins_over_the_general_one_for_its_part_only(self) -> None:
        body = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "body", 60), OPTIONS)
        description = limits.judge_load(MeasuredLoad("notes/a.md", "m", "notes", "description", 11), OPTIONS)
        self.assertEqual((body["limit"], body["over"]), (OPTIONS["content_type_limits"]["notes"]["body_chars"], False))
        self.assertEqual((description["limit"], description["over"]), (OPTIONS["load_limits"]["description_chars"], True))

    def test_a_piece_of_always_on_text_has_no_limit_unless_its_content_type_sets_one(self) -> None:
        judged = limits.judge_load(MeasuredLoad("main.md", "m", "rules", "always_on", 10_000), OPTIONS)
        self.assertEqual((judged["limit"], judged["over"]), (None, False))

    def test_the_body_of_an_exempt_procedure_is_never_over_by_its_name_while_its_description_is_judged(self) -> None:
        body = limits.judge_load(MeasuredLoad("any/file.md", "m", "procedures", "body", 1_000, "close-till"), OPTIONS)
        self.assertEqual((body["exempt"], body["over"]), (True, False))
        description = limits.judge_load(MeasuredLoad("any/file.md", "m", "procedures", "description", 1_000, "close-till"), OPTIONS)
        self.assertEqual((description["exempt"], description["over"]), (False, True))

    def test_a_body_whose_path_names_an_exempt_procedure_without_its_name_is_judged(self) -> None:
        for load in (MeasuredLoad("commands/close-till.md", "m", "procedures", "body", 1_000), MeasuredLoad("notes/a.md", "m", "notes", "body", 1_000, "close-till")):
            with self.subTest(load=load):
                self.assertTrue(limits.judge_load(load, OPTIONS)["over"])

    def test_the_headroom_lowers_the_size_that_is_reported(self) -> None:
        limit = OPTIONS["load_limits"]["description_chars"]
        load = MeasuredLoad("a.md", "m", "notes", "description", limit - 1)
        self.assertFalse(limits.judge_load(load, OPTIONS)["over"])
        self.assertTrue(limits.judge_load(load, {**OPTIONS, "headroom_percent": 50})["over"])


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


if __name__ == "__main__":
    unittest.main()
