"""Tests of the flags of an entry: a low impact, an ended probation, a confirmed entry, a date that cannot be read, and the checks of the options."""

# IMPORTS ---------------------------------------------------------------- #

import datetime
import importlib.util
import sys
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

FLAGS_FILE = Path(__file__).resolve().parents[3] / "wiring" / "shared" / "flags.py"
OPTIONS = {"probation_days": 30, "admit_from_impact": 5}
ADDED = datetime.date(2026, 1, 1)

# HELPERS ---------------------------------------------------------------- #


def load_flags():
    """Import the flags file by its path, writing no bytecode beside it."""
    spec = importlib.util.spec_from_file_location("content_scoring_flags", FLAGS_FILE)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


def entry(**metadata) -> dict:
    """Build the metadata of an entry in its form."""
    return {"content_type": "recipes", "name": "proof-twice", "kind": "rule", "metadata": metadata}


# VARIABLES ---------------------------------------------------------------- #

flags = load_flags()
PROBATION_END = ADDED + datetime.timedelta(days=OPTIONS["probation_days"])

# CORE - TESTS ---------------------------------------------------------------- #


class FlagsTest(unittest.TestCase):
    def test_an_impact_below_the_admitting_score_is_flagged_and_one_at_it_is_not(self) -> None:
        low = flags.flags_of(entry(impact=OPTIONS["admit_from_impact"] - 1), OPTIONS, ADDED)
        self.assertEqual(len(low), 1)
        self.assertTrue(low[0].startswith("recipes rule proof-twice: impact"))
        self.assertEqual(flags.flags_of(entry(impact=OPTIONS["admit_from_impact"]), OPTIONS, ADDED), [])

    def test_an_impact_that_is_no_number_is_never_flagged(self) -> None:
        self.assertEqual(flags.flags_of(entry(impact="low"), OPTIONS, ADDED), [])

    def test_a_probation_is_flagged_from_the_day_it_ends_unless_the_entry_is_confirmed(self) -> None:
        added = ADDED.isoformat()
        self.assertEqual(flags.flags_of(entry(date=added), OPTIONS, PROBATION_END - datetime.timedelta(days=1)), [])
        ended = flags.flags_of(entry(date=added), OPTIONS, PROBATION_END)
        self.assertEqual(len(ended), 1)
        self.assertIn(PROBATION_END.isoformat(), ended[0])
        self.assertEqual(flags.flags_of(entry(date=added, confirmed=PROBATION_END.isoformat()), OPTIONS, PROBATION_END), [])

    def test_a_date_that_is_not_year_month_day_is_flagged_and_an_entry_without_fields_is_not(self) -> None:
        self.assertIn("not written as year-month-day", flags.flags_of(entry(date="soon"), OPTIONS, ADDED)[0])
        self.assertEqual(flags.flags_of(entry(), OPTIONS, ADDED), [])


class OptionProblemsTest(unittest.TestCase):
    def test_usable_options_have_no_problem_and_each_wrong_option_is_one(self) -> None:
        self.assertEqual(flags.option_problems(OPTIONS), [])
        self.assertEqual(len(flags.option_problems({"probation_days": -1, "admit_from_impact": True})), 2)


if __name__ == "__main__":
    unittest.main()
