"""Tests of the limits' settings: the check of the option, the limits of each tier from the profile, and the settings file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import stock_limits
from baseline.features.issues.issues import Issues
from lib.files.python_file import load_python_file
from lib.forms.worker_tiers import WORKER_TIERS
from lib.options.settings_file import check_options

kit = load_python_file(Path(__file__).resolve().parent / "limits_test_case.py", once=True)

SETTINGS = kit.SETTINGS
DEFAULT_OPTIONS = kit.DEFAULT_OPTIONS
MODULE_KEY = kit.MODULE_KEY
SMALLEST = kit.SMALLEST

# HELPERS ---------------------------------------------------------------- #


def context_with(changes: dict) -> SimpleNamespace:
    """Give what a connector reads of the limits: the engine's own, and those in effect with the changes given."""
    return SimpleNamespace(module_key=MODULE_KEY, issues=Issues(), limits=stock_limits(changes), limit_defaults=stock_limits())


# CORE - TESTS ---------------------------------------------------------------- #


class OptionsTest(unittest.TestCase):
    def test_the_default_of_the_guard_can_be_used_and_another_kind_takes_it(self) -> None:
        self.assertEqual(check_options(DEFAULT_OPTIONS, SETTINGS.OPTION_CHECKS, DEFAULT_OPTIONS).problems, [])
        checked = check_options({SETTINGS.GUARD_OPTION: "yes"}, SETTINGS.OPTION_CHECKS, DEFAULT_OPTIONS)
        self.assertEqual(len(checked.problems), 1)
        self.assertEqual(checked.values[SETTINGS.GUARD_OPTION], DEFAULT_OPTIONS[SETTINGS.GUARD_OPTION])


class TierLimitsTest(unittest.TestCase):
    def test_an_unusable_token_step_is_one_issue_and_takes_the_engines_own_value(self) -> None:
        own = stock_limits()["workers"]["tiers"][SMALLEST][SETTINGS.TOKEN_STEP]
        context = context_with({"workers": {"tiers": {SMALLEST: {SETTINGS.TOKEN_STEP: 0}}}})
        self.assertEqual(SETTINGS.read_tier_limits(context)[SMALLEST][SETTINGS.TOKEN_STEP], own)
        self.assertEqual(len(context.issues.as_dicts()), 1)

    def test_an_unusable_headroom_is_one_issue_and_takes_the_engines_own_value(self) -> None:
        context = context_with({"workers": {SETTINGS.HEADROOM_PERCENT: 100}})
        self.assertEqual(SETTINGS.read_headroom(context), stock_limits()["workers"][SETTINGS.HEADROOM_PERCENT])
        self.assertEqual(len(context.issues.as_dicts()), 1)

    def test_each_tier_has_the_limits_that_the_profile_states_for_it(self) -> None:
        turns = stock_limits()["workers"]["tiers"][SMALLEST][SETTINGS.TURNS] + 1
        context = context_with({"workers": {"tiers": {SMALLEST: {SETTINGS.TURNS: turns}}}})
        tiers = SETTINGS.read_tier_limits(context)
        self.assertEqual(set(tiers), set(WORKER_TIERS))
        self.assertEqual(tiers[SMALLEST][SETTINGS.TURNS], turns)
        self.assertEqual(context.issues.as_dicts(), [])

    def test_by_default_no_limit_of_a_tier_is_below_that_of_a_smaller_one(self) -> None:
        tiers = stock_limits()["workers"]["tiers"]
        for name in SETTINGS.LIMIT_MINIMUMS:
            with self.subTest(limit=name):
                values = [tiers[tier][name] for tier in WORKER_TIERS]
                self.assertEqual(values, sorted(values))


class SettingsFileTest(kit.LimitsTestCase):
    def test_the_settings_file_holds_the_headroom(self) -> None:
        self.write_settings(headroom_percent=7)
        self.assertEqual(SETTINGS.read_limit_settings(self.wired, MODULE_KEY)[SETTINGS.HEADROOM_PERCENT], 7)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
