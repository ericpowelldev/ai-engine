"""Tests of current_flow.py and the session_flow.py that it reads: the line for the session's flow, the status line group, the starting flow, and each refusal."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.flow import DEFAULT_FLOW
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

STARTING_FLOW_NAME = "bake"

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(Path(__file__).resolve().parent / "flow_test_case.py", "flows_test_case", once=True)
SELECT_FLOW = helpers.SELECT_FLOW
CURRENT_FLOW = helpers.CURRENT_FLOW
SESSION_ID = helpers.SESSION_ID
MODULE_FOLDER = helpers.MODULE_FOLDER
FLOW_LINE = helpers.SESSION_FLOW.FLOW_LINE
STARTING_FLOW_LINE = helpers.SESSION_FLOW.STARTING_FLOW_LINE

# CORE - TESTS ---------------------------------------------------------------- #


class CurrentFlowTest(helpers.FlowScriptCase):
    def test_default_is_printed_alone_whether_chosen_or_started_in(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.run_script(SELECT_FLOW, [DEFAULT_FLOW])
        self.assertEqual(nothing[:2], (0, FLOW_LINE.format(flow=DEFAULT_FLOW) + "\n"))
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)

    def status_line(self) -> str:
        """Run `current` for the status line and give its output, after checking that it succeeded."""
        code, output, _messages = self.run_script(CURRENT_FLOW, ["--status-line"])
        self.assertEqual(code, 0)
        return output

    def test_the_status_line_group_is_the_capitalized_flow_and_its_label_each_in_its_color(self) -> None:
        cases = ((None, DEFAULT_FLOW.capitalize()), ("seedSwap", "SeedSwap"), (DEFAULT_FLOW, DEFAULT_FLOW.capitalize()))
        for flow, shown in cases:
            with self.subTest(flow=flow):
                if flow:
                    self.run_script(SELECT_FLOW, [flow])
                self.assertEqual(self.status_line(), f"{CURRENT_FLOW.PINK}{shown}{CURRENT_FLOW.GRAY} ({CURRENT_FLOW.STATUS_LINE_LABEL})\n")

    def test_a_session_with_no_selection_gets_the_marked_starting_flow_and_its_own_choice_wins(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.set_starting_flow(STARTING_FLOW_NAME)
        starting = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(starting[0], 0)
        self.assertEqual(starting[1], STARTING_FLOW_LINE.format(flow=STARTING_FLOW_NAME) + "\n")
        self.assertNotEqual(starting[1], nothing[1])
        self.assertEqual(self.status_line(), f"{CURRENT_FLOW.PINK}{STARTING_FLOW_NAME.capitalize()}{CURRENT_FLOW.GRAY} ({CURRENT_FLOW.STATUS_LINE_LABEL})\n")
        self.run_script(SELECT_FLOW, ["order"])
        selected = self.run_script(CURRENT_FLOW, [])
        self.assertIn("order", selected[1])
        self.assertNotIn(STARTING_FLOW_NAME, selected[1])
        self.run_script(SELECT_FLOW, [DEFAULT_FLOW])
        self.assertEqual(self.run_script(CURRENT_FLOW, [])[:2], (0, FLOW_LINE.format(flow=DEFAULT_FLOW) + "\n"))

    def test_a_blank_starting_flow_or_an_unusable_settings_file_gives_default(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.set_starting_flow("")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)
        (self.wired / self.wired_module / "flows.json").write_text("not json", encoding="utf-8")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)

    def test_without_the_session_or_its_wired_folder_nothing_is_selected(self) -> None:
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
