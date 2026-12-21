"""Tests of the scripts `select` and `current`: the session's flow in the state folder that the places file of a temporary wired folder names, the flow's name alone, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import PLACES_FILE_NAME
from baseline.launching.variables import ENTRY_NAME_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.sessions.values import SESSION_ID_VARIABLE, read_values

# CONSTANTS ---------------------------------------------------------------- #

FLOWS_FOLDER = Path(__file__).resolve().parents[3] / "utils" / "flows"
SESSION_ID = "session-1"
# The sibling files that the scripts import by name, taken out of the loaded modules again so that no other test finds them.
SIBLING_NAMES = ("flow_settings", "session_flow", "validate")
ENTRY_NAME = "flows-entry"
DEFAULT_FLOW_NAME = "bake"

# HELPERS ---------------------------------------------------------------- #


def flow_script(name: str):
    """Import a script of this folder by its path, as the runner starts it, with its folder first on the import path and no bytecode written."""
    sys.path.insert(0, str(FLOWS_FOLDER))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(f"content_type_flows_{name}", FLOWS_FOLDER / f"{name}.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode
        sys.path.remove(str(FLOWS_FOLDER))
        for sibling in SIBLING_NAMES:
            sys.modules.pop(sibling, None)


# VARIABLES ---------------------------------------------------------------- #

SELECT_FLOW = flow_script("select_flow")
CURRENT_FLOW = flow_script("current_flow")

# CORE - TESTS ---------------------------------------------------------------- #


class FlowScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.wired = root / "wired"
        places = places_of(root / "profile", root / "engine", {ENTRY_NAME: FLOWS_FOLDER.parents[1]})
        write_json(self.wired / PLACES_FILE_NAME, places.to_dict())
        self.state = Path(places.state_folder)
        self.environ = {ENTRY_NAME_VARIABLE: ENTRY_NAME, WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}

    def run_script(self, script, argv: Sequence[str], environ: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
        """Run a script's main and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = script.main(list(argv), self.environ if environ is None else environ)
        return code, output.getvalue(), messages.getvalue()

    def test_a_selected_flow_is_a_value_of_the_session_and_the_line_names_it(self) -> None:
        code, output, _messages = self.run_script(SELECT_FLOW, ["order"])
        self.assertEqual(code, 0)
        self.assertEqual(read_values(self.state, SESSION_ID), {"flow": "order"})
        self.assertEqual(self.run_script(CURRENT_FLOW, [str(self.wired)])[:2], (0, output))
        self.assertIn("order", output)

    def test_the_lines_of_a_flow_of_the_default_behavior_and_of_nothing_selected_differ(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(nothing[0], 0)
        self.run_script(SELECT_FLOW, ["--default"])
        default = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(default[0], 0)
        self.run_script(SELECT_FLOW, ["order"])
        flow = self.run_script(CURRENT_FLOW, [])
        self.assertEqual(len({nothing[1], default[1], flow[1]}), 3)

    def test_the_name_option_prints_only_a_selected_flow_s_name(self) -> None:
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, ""))
        self.run_script(SELECT_FLOW, ["--default"])
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, ""))
        self.run_script(SELECT_FLOW, ["order"])
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name", str(self.wired)])[:2], (0, "order\n"))

    def set_default_flow(self, flow: str) -> None:
        """Write the settings file of this module's entry in the temporary wired folder, with the default flow."""
        write_json(self.wired / ENTRY_NAME / "flows.json", {"default_flow": flow})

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
        self.run_script(SELECT_FLOW, ["--default"])
        chosen = self.run_script(CURRENT_FLOW, [])
        self.assertNotIn(DEFAULT_FLOW_NAME, chosen[1])
        self.assertEqual(self.run_script(CURRENT_FLOW, ["--name"])[:2], (0, ""))

    def test_an_empty_default_flow_or_an_unusable_settings_file_gives_no_flow(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        self.set_default_flow("")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)
        (self.wired / ENTRY_NAME / "flows.json").write_text("not json", encoding="utf-8")
        self.assertEqual(self.run_script(CURRENT_FLOW, []), nothing)

    def test_without_the_session_or_its_wired_folder_no_flow_is_selected(self) -> None:
        nothing = self.run_script(CURRENT_FLOW, [])
        for environ in ({ENTRY_NAME_VARIABLE: ENTRY_NAME, WIRED_FOLDER_VARIABLE: str(self.wired)}, {SESSION_ID_VARIABLE: SESSION_ID}):
            with self.subTest(environ=environ):
                self.assertEqual(self.run_script(CURRENT_FLOW, [], environ), nothing)

    def test_a_places_file_that_cannot_be_used_is_refused(self) -> None:
        environ = {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}
        code, output, messages = self.run_script(CURRENT_FLOW, [], environ)
        self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
        self.assertTrue(messages.strip())

    def test_each_unusable_choice_session_or_wired_folder_is_refused_and_keeps_nothing(self) -> None:
        cases = [
            ([], self.environ),
            (["order", "--default"], self.environ),
            ([SELECT_FLOW.NO_FLOW_NAME], self.environ),
            (["order"], {WIRED_FOLDER_VARIABLE: str(self.wired)}),
            (["order"], {SESSION_ID_VARIABLE: SESSION_ID}),
            (["order"], {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, output, messages = self.run_script(SELECT_FLOW, argv, environ)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
