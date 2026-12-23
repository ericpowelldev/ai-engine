"""Tests of current_flow.py and the session_flow.py that it reads: the line for the session's flow, the flow's name alone, the default flow, and each refusal."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_FLOW_NAME = "bake"

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(Path(__file__).resolve().parent / "flow_test_case.py", "flows_test_case", once=True)
SELECT_FLOW = helpers.SELECT_FLOW
CURRENT_FLOW = helpers.CURRENT_FLOW
SESSION_ID = helpers.SESSION_ID
MODULE_FOLDER = helpers.MODULE_FOLDER
MODULE_KEY = helpers.MODULE_KEY

# CORE - TESTS ---------------------------------------------------------------- #


class CurrentFlowTest(helpers.FlowScriptCase):
    def test_the_lines_of_a_selected_flow_and_of_nothing_selected_differ(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.run_script(SELECT_FLOW, ["order"])
        flow = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(nothing[0], 0)
        self.assertEqual(flow[0], 0)
        self.assertNotEqual(nothing[1], flow[1])

    def test_the_name_option_prints_only_a_selected_flow_s_name(self) -> None:
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, ""))
        self.run_script(SELECT_FLOW, ["order"])
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, "order\n"))

    def set_default_flow(self, flow: str) -> None:
        """Write this module's settings file in the temporary wired folder, with the default flow."""
        write_json(self.wired / self.wired_module / "flows.json", {"default_flow": flow})

    def test_a_session_with_no_selection_gets_the_marked_default_flow_and_its_own_choice_wins(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.set_default_flow(DEFAULT_FLOW_NAME)
        default = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(default[0], 0)
        self.assertIn(DEFAULT_FLOW_NAME, default[1])
        self.assertNotEqual(default[1], nothing[1])
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, DEFAULT_FLOW_NAME + "\n"))
        self.run_script(SELECT_FLOW, ["order"])
        selected = self.run_script(CURRENT_FLOW, [])
        self.assertIn("order", selected[1])
        self.assertNotIn(DEFAULT_FLOW_NAME, selected[1])

    def test_an_empty_default_flow_or_an_unusable_settings_file_gives_no_flow(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.set_default_flow("")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)
        (self.wired / self.wired_module / "flows.json").write_text("not json", encoding="utf-8")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)

    def test_without_the_session_or_its_wired_folder_no_flow_is_selected(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        for environ in ({MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER), WIRED_FOLDER_VARIABLE: str(self.wired)}, {SESSION_ID_VARIABLE: SESSION_ID}):
            with self.subTest(environ=environ):
                self.assertEqual(self.run_script(CURRENT_FLOW, [], environ), nothing)

    def test_a_damaged_values_file_is_refused_by_both_scripts_and_kept(self) -> None:
        path = make_session_folder(self.sessions, SESSION_ID) / VALUES_FILE_NAME
        path.write_text("{broken", encoding="utf-8")
        for script, argv in ((CURRENT_FLOW, []), (SELECT_FLOW, ["order"])):
            code, output, messages = self.run_script(script, argv)
            self.assertNotEqual(code, 0)
            self.assertEqual(output, "")
            self.assertIn(VALUES_FILE_NAME, messages)
        self.assertEqual(path.read_text(encoding="utf-8"), "{broken")

    def test_a_places_file_that_cannot_be_used_is_refused(self) -> None:
        environ = {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}
        code, output, messages = self.run_script(CURRENT_FLOW, [], environ)
        self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
        self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()
