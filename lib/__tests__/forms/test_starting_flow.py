"""Tests of the starting flow form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.__tests__.forms.handed_values import Handed
from lib.forms.starting_flow import STARTING_FLOW, build_starting_flow, handed_starting_flow

# CORE - STARTING FLOW TESTS ---------------------------------------------------------------- #


class StartingFlowTest(unittest.TestCase):
    def test_the_last_starting_flow_in_its_form_wins_and_each_other_value_is_a_problem(self) -> None:
        handoffs = Handed({STARTING_FLOW: [build_starting_flow("bake"), build_starting_flow("order"), build_starting_flow(" "), "order"]})
        flow, problems = handed_starting_flow(handoffs)
        self.assertEqual((flow, len(problems)), ("order", 2))

    def test_no_starting_flow_handed_is_an_empty_name(self) -> None:
        self.assertEqual(handed_starting_flow(Handed({})), ("", []))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
