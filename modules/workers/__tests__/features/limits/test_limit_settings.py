"""Tests of the limits' settings: the checks of the options, the limits of each tier, and the settings file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file
from lib.forms.worker_tiers import WORKER_TIERS
from lib.options.settings_file import check_options

kit = load_python_file(Path(__file__).resolve().parent / "limits_test_case.py", once=True)

SETTINGS = kit.SETTINGS
DEFAULT_OPTIONS = kit.DEFAULT_OPTIONS
LARGEST = kit.LARGEST
MODULE_KEY = kit.MODULE_KEY
SMALLEST = kit.SMALLEST
options_with = kit.options_with

# CORE - TESTS ---------------------------------------------------------------- #


class OptionsTest(unittest.TestCase):
    def test_the_default_options_can_be_used(self) -> None:
        checked = check_options(DEFAULT_OPTIONS, SETTINGS.OPTION_CHECKS, DEFAULT_OPTIONS)
        self.assertEqual((checked.problems, checked.values), ([], {name: DEFAULT_OPTIONS[name] for name in SETTINGS.OPTION_CHECKS}))

    def test_each_unusable_option_is_one_problem_and_takes_its_default(self) -> None:
        cases = [
            {"guard": "yes"},
            {"turn_limit": -1},
            {"soft_token_limit": 0},
            {"soft_token_step": True},
            {"tier_limits": []},
            {"tier_limits": {"huge": {"turn_limit": 5}}},
            {"tier_limits": {SMALLEST: {"turns": 5}}},
            {"tier_limits": {SMALLEST: {"turn_limit": 1.5}}},
            {"headroom_percent": 100},
            {"headroom_percent": 5.5},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                checked = check_options(options_with(**changes), SETTINGS.OPTION_CHECKS, DEFAULT_OPTIONS)
                self.assertEqual(len(checked.problems), 1)
                [name] = changes
                self.assertEqual(checked.values[name], DEFAULT_OPTIONS[name])

    def test_the_headroom_is_a_general_option_and_not_a_limit_of_a_tier(self) -> None:
        checked = check_options(options_with(tier_limits={SMALLEST: {SETTINGS.HEADROOM_PERCENT_OPTION: 10}}), SETTINGS.OPTION_CHECKS, DEFAULT_OPTIONS)
        self.assertEqual(len(checked.problems), 1)

    def test_a_tiers_own_limits_lay_over_the_general_ones(self) -> None:
        options = options_with(tier_limits={SMALLEST: {"turn_limit": DEFAULT_OPTIONS["turn_limit"] + 1}})
        limits = SETTINGS.limits_by_tier(options)
        self.assertEqual(set(limits), set(WORKER_TIERS))
        self.assertEqual(limits[SMALLEST]["turn_limit"], DEFAULT_OPTIONS["turn_limit"] + 1)
        self.assertEqual(limits[SMALLEST]["soft_token_limit"], DEFAULT_OPTIONS["soft_token_limit"])
        self.assertEqual(limits[LARGEST]["turn_limit"], DEFAULT_OPTIONS["turn_limit"])

    def test_by_default_no_limit_of_a_tier_is_below_that_of_a_smaller_one(self) -> None:
        limits = SETTINGS.limits_by_tier(DEFAULT_OPTIONS)
        for name in SETTINGS.LIMIT_MINIMUMS:
            with self.subTest(limit=name):
                values = [limits[tier][name] for tier in WORKER_TIERS]
                self.assertEqual(values, sorted(values))


class SettingsFileTest(kit.LimitsTestCase):
    def test_the_settings_file_holds_the_headroom(self) -> None:
        self.write_settings(headroom_percent=7)
        self.assertEqual(SETTINGS.read_limit_settings(self.wired, MODULE_KEY)[SETTINGS.HEADROOM_PERCENT_OPTION], 7)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
