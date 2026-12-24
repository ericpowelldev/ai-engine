"""Tests of reading one group of the limits by its checks."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from types import MappingProxyType, SimpleNamespace

from lib.options.limits import check_limits, read_limits
from lib.options.number_checks import is_count
from lib.options.settings_file import CheckedOptions, OptionCheck

# CONSTANTS ---------------------------------------------------------------- #

checks = {"loaves": OptionCheck(lambda value: is_count(value, 1), "a whole number of 1 or more")}

# CORE - TESTS ---------------------------------------------------------------- #


class CheckLimitsTest(unittest.TestCase):
    def test_a_limit_in_its_range_is_given_and_one_that_the_checks_do_not_name_is_left_out(self) -> None:
        limits = {"oven": {"loaves": 4, "trays": 2}}
        self.assertEqual(check_limits(limits, {"oven": {"loaves": 9}}, "oven", checks), CheckedOptions({"loaves": 4}, []))

    def test_a_limit_outside_its_range_takes_the_engines_own_value_with_one_problem_that_names_it(self) -> None:
        checked = check_limits({"oven": {"loaves": 0}}, {"oven": {"loaves": 9}}, "oven", checks)
        self.assertEqual(checked.values, {"loaves": 9})
        [problem] = checked.problems
        for text in ("limit oven.loaves", checks["loaves"].wanted):
            self.assertIn(text, problem)

    def test_a_limit_or_a_group_that_nobody_states_is_none_with_no_problem(self) -> None:
        for limits in ({}, {"oven": {}}):
            with self.subTest(limits=limits):
                self.assertEqual(check_limits(limits, limits, "oven", checks), CheckedOptions({"loaves": None}, []))

    def test_a_dotted_group_leads_to_the_limits_inside_another(self) -> None:
        checked = check_limits({"oven": {"sizes": {"sm": {"loaves": 0}}}}, {"oven": {"sizes": {"sm": {"loaves": 3}}}}, "oven.sizes.sm", checks)
        self.assertEqual(checked.values, {"loaves": 3})
        self.assertIn("oven.sizes.sm.loaves", checked.problems[0])


class ReadLimitsTest(unittest.TestCase):
    def read(self, reports: bool):
        """Read a limit outside its range from the read-only limits of a context, and give the values with the issues."""
        added = []
        issues = SimpleNamespace(add=lambda source, message: added.append((source, message)), module_source=str)
        limits, defaults = (MappingProxyType({"oven": MappingProxyType({"loaves": count})}) for count in (0, 9))
        context = SimpleNamespace(limits=limits, limit_defaults=defaults, issues=issues, module_key="bakery")
        return read_limits(context, "oven", checks, reports), added

    def test_a_problem_is_an_issue_of_the_module(self) -> None:
        values, [(source, message)] = self.read(reports=True)
        self.assertEqual((values, source), ({"loaves": 9}, "bakery"))
        self.assertIn("oven.loaves", message)

    def test_a_connector_that_does_not_report_gets_the_same_values(self) -> None:
        self.assertEqual(self.read(reports=False), ({"loaves": 9}, []))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
