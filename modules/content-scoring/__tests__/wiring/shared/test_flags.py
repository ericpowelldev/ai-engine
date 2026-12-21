"""Tests of the flags of an entry: a low impact, an ended probation, a confirmed entry, a date that cannot be read, and the checks of the options."""

# IMPORTS ---------------------------------------------------------------- #

import datetime
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.options.settings_file import check_options

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
OPTIONS = {"probation_days": 30, "admit_from_impact": 5}
ADDED = datetime.date(2026, 1, 1)

# HELPERS ---------------------------------------------------------------- #


def entry(**metadata) -> dict:
    """Build the metadata of an entry in its form."""
    return {"content_type": "recipes", "name": "proof-twice", "kind": "rule", "metadata": metadata}


# VARIABLES ---------------------------------------------------------------- #

flags = wiring_file(MODULE_FOLDER, "shared", "flags")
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


class OptionChecksTest(unittest.TestCase):
    def test_options_of_the_right_form_have_no_problem_and_each_wrong_option_takes_its_default_with_one(self) -> None:
        defaults = {"probation_days": OPTIONS["probation_days"] + 1, "admit_from_impact": OPTIONS["admit_from_impact"] + 1}
        self.assertEqual(check_options(OPTIONS, flags.OPTION_CHECKS, defaults).problems, [])
        checked = check_options({"probation_days": -1, "admit_from_impact": True}, flags.OPTION_CHECKS, defaults)
        self.assertEqual((len(checked.problems), checked.values), (2, defaults))


if __name__ == "__main__":
    unittest.main()
