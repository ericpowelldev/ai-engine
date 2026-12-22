"""Tests of the variables of a session: a launch clears every variable an earlier session left, the session's identifier included, and the envs of a profile that a script receives are only the usable ones."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.features.launching.variables import MACHINE_VARIABLES, SESSION_VARIABLES, WIRED_FOLDER_VARIABLE, env_variables, session_environment, session_variables
from lib.sessions.values import SESSION_ID_VARIABLE

# CORE - VARIABLES TESTS ---------------------------------------------------------------- #


class SessionEnvironmentTest(unittest.TestCase):
    def test_the_session_identifier_is_a_variable_of_a_session(self) -> None:
        self.assertIn(SESSION_ID_VARIABLE, SESSION_VARIABLES)

    def test_every_variable_of_an_earlier_session_is_cleared_and_other_variables_kept(self) -> None:
        earlier = {name: "earlier" for name in SESSION_VARIABLES}
        environment = session_environment({**earlier, "PATH": "/bin"}, {WIRED_FOLDER_VARIABLE: "/wired"})
        self.assertEqual(environment, {"PATH": "/bin", WIRED_FOLDER_VARIABLE: "/wired"})

    def test_a_launch_sets_no_session_identifier(self) -> None:
        self.assertNotIn(SESSION_ID_VARIABLE, session_variables("/profile", None, "/wired", "/engine", "brand"))


class EnvVariablesTest(unittest.TestCase):
    def test_envs_are_set_as_written_and_each_unusable_one_is_skipped_with_a_line(self) -> None:
        machine_name = sorted(MACHINE_VARIABLES)[0]
        envs = {
            "RECIPES": "~/recipes",
            "BAD NAME": "x",
            "HOLDS_NULL": "a\0b",
            SESSION_ID_VARIABLE.lower(): "x",
            "PATH": "x",
            "home": "x",
            SESSION_VARIABLES[0]: "x",
            machine_name: "x",
        }
        kept, lines = env_variables(envs)
        self.assertEqual(kept, {"RECIPES": "~/recipes"})
        self.assertEqual(len(lines), 7)


if __name__ == "__main__":
    unittest.main()
