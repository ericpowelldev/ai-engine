"""Tests of the session's flow: reading the session value and choosing between it and a starting flow."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lib.sessions.flow import DEFAULT_FLOW, FLOW_VALUE_NAME, flow_in_effect, session_flow
from lib.sessions.values import set_value

# CORE - TESTS ---------------------------------------------------------------- #


class SessionFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.sessions_folder = Path(temporary.name)

    def test_the_session_value_is_the_flow_and_a_session_with_none_has_none(self) -> None:
        self.assertEqual(session_flow(self.sessions_folder, "s1"), "")
        set_value(self.sessions_folder, "s1", FLOW_VALUE_NAME, "review")
        self.assertEqual(session_flow(self.sessions_folder, "s1"), "review")
        self.assertEqual(session_flow(self.sessions_folder, "s2"), "")

    def test_an_identifier_that_is_not_safe_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            session_flow(self.sessions_folder, "../x")


class FlowInEffectTest(unittest.TestCase):
    def test_the_session_flow_wins_over_the_starting_flow(self) -> None:
        self.assertEqual(flow_in_effect("review", "plain"), ("review", False))

    def test_the_starting_flow_applies_without_a_session_flow(self) -> None:
        self.assertEqual(flow_in_effect("", "plain"), ("plain", True))

    def test_default_is_a_starting_flow_and_a_choice_that_wins_over_one(self) -> None:
        self.assertEqual(flow_in_effect("", DEFAULT_FLOW), (DEFAULT_FLOW, True))
        self.assertEqual(flow_in_effect(DEFAULT_FLOW, "plain"), (DEFAULT_FLOW, False))


if __name__ == "__main__":
    unittest.main()
