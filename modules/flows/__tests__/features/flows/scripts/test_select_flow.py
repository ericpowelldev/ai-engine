"""Tests of select_flow.py: the script that stores the session's flow in the sessions folder that the places file of a temporary wired folder names, and each refusal."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import unittest
from pathlib import Path

from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.flow import DEFAULT_FLOW
from lib.sessions.values import SESSION_ID_VARIABLE, read_values

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(Path(__file__).resolve().parent / "flow_test_case.py", "flows_test_case", once=True)
SELECT_FLOW = helpers.SELECT_FLOW
CURRENT_FLOW = helpers.CURRENT_FLOW
SESSION_ID = helpers.SESSION_ID

# CORE - TESTS ---------------------------------------------------------------- #


class SelectFlowTest(helpers.FlowScriptCase):
    def test_a_selected_flow_is_a_value_of_the_session_and_the_line_names_it(self) -> None:
        code, output, _messages = self.run_script(SELECT_FLOW, ["order"])
        self.assertEqual(code, 0)
        self.assertEqual(read_values(self.sessions, SESSION_ID), {"flow": "order"})
        self.assertEqual(self.run_script(CURRENT_FLOW, [])[:2], (0, output))
        self.assertIn("order", output)

    def test_default_is_selected_like_a_flow_and_leaves_the_one_kept(self) -> None:
        self.run_script(SELECT_FLOW, ["order"])
        code, output, _messages = self.run_script(SELECT_FLOW, [DEFAULT_FLOW])
        self.assertEqual(code, 0)
        self.assertEqual(read_values(self.sessions, SESSION_ID), {"flow": DEFAULT_FLOW})
        self.assertEqual(self.run_script(CURRENT_FLOW, [])[:2], (0, output))
        self.assertIn(DEFAULT_FLOW, output)

    def test_each_unusable_choice_session_or_wired_folder_is_refused_and_keeps_nothing(self) -> None:
        cases = [
            ([], self.environ),
            (["  "], self.environ),
            (["order"], {WIRED_FOLDER_VARIABLE: str(self.wired)}),
            (["order"], {SESSION_ID_VARIABLE: SESSION_ID}),
            (["order"], {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, output, messages = self.run_script(SELECT_FLOW, argv, environ)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())
        self.assertFalse(self.sessions.exists())

    def test_a_name_that_is_no_flow_is_refused_with_the_flows_to_choose_from_and_leaves_the_one_kept(self) -> None:
        self.run_script(SELECT_FLOW, ["order"])
        code, output, messages = self.run_script(SELECT_FLOW, ["ordr"])
        self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
        for name in ("ordr", DEFAULT_FLOW, *helpers.ROUTED_FLOWS):
            self.assertIn(name, messages)
        self.assertEqual(read_values(self.sessions, SESSION_ID), {"flow": "order"})

    def test_without_a_settings_file_only_default_can_be_selected(self) -> None:
        (self.wired / self.wired_module / "flows.json").unlink()
        self.assertEqual(self.run_script(SELECT_FLOW, ["order"])[0], USAGE_EXIT_CODE)
        self.assertEqual(self.run_script(SELECT_FLOW, [DEFAULT_FLOW])[0], 0)

    def test_the_option_default_is_refused_by_the_arguments_and_keeps_nothing(self) -> None:
        messages = io.StringIO()
        with contextlib.redirect_stderr(messages), self.assertRaises(SystemExit) as raised:
            SELECT_FLOW.main(["--default"], self.environ)
        self.assertNotEqual(raised.exception.code, 0)
        self.assertIn("--default", messages.getvalue())
        self.assertFalse(self.sessions.exists())


if __name__ == "__main__":
    unittest.main()
