"""Tests of the on-demand pointers form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.on_demand_pointers import build_on_demand_pointers, on_demand_pointers_problem

# CORE - ON-DEMAND POINTERS TESTS ---------------------------------------------------------------- #


class OnDemandPointersTest(unittest.TestCase):
    def test_the_line_may_be_empty_only_when_the_pointers_are_off(self) -> None:
        self.assertIsNone(on_demand_pointers_problem(build_on_demand_pointers(True, "Load it.")))
        self.assertIsNone(on_demand_pointers_problem(build_on_demand_pointers(False, "")))
        for value in ({"enabled": True, "line": ""}, {"enabled": "yes", "line": "a"}, {"enabled": False}, None):
            with self.subTest(value=value):
                self.assertIsNotNone(on_demand_pointers_problem(value))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
