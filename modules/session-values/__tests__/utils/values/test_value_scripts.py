"""Tests of the scripts `get` and `set`: the session's values in the state folder that the places file of a temporary wired folder names, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import PLACES_FILE_NAME
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.sessions.values import SESSION_ID_VARIABLE, read_values

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
VALUES_FOLDER = MODULE_FOLDER / "utils" / "values"
SESSION_ID = "session-1"
OTHER_SESSION_ID = "session-2"

# HELPERS ---------------------------------------------------------------- #


def value_script(name: str):
    """Import a script of this folder by its path, as the runner starts it, with its folder first on the import path and no bytecode written."""
    sys.path.insert(0, str(VALUES_FOLDER))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(f"session_values_{name}", VALUES_FOLDER / f"{name}.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode
        sys.path.remove(str(VALUES_FOLDER))


# VARIABLES ---------------------------------------------------------------- #

GET_VALUE = value_script("get_value")
SET_VALUE = value_script("set_value")

# CORE - TESTS ---------------------------------------------------------------- #


class ValueScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.wired = root / "wired"
        places = places_of(root / "profile", root / "engine", {})
        write_json(self.wired / PLACES_FILE_NAME, places.to_dict())
        self.state = Path(places.state_folder)
        self.environ = {WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}

    def run_script(self, script, argv: Sequence[str], environ: Dict[str, str] = None) -> Tuple[int, str, str]:
        """Run a script's main and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = script.main(list(argv), self.environ if environ is None else environ)
        return code, output.getvalue(), messages.getvalue()

    def test_a_kept_value_reads_back_by_name_and_among_every_value(self) -> None:
        self.assertEqual(self.run_script(SET_VALUE, ["flow", "build it"])[:2], (0, "flow: build it\n"))
        self.run_script(SET_VALUE, ["alpha", "first"])
        self.assertEqual(self.run_script(GET_VALUE, ["flow"])[:2], (0, "build it\n"))
        self.assertEqual(self.run_script(GET_VALUE, [])[:2], (0, "alpha: first\nflow: build it\n"))

    def test_an_unknown_name_prints_nothing(self) -> None:
        self.assertEqual(self.run_script(GET_VALUE, ["missing"]), (0, "", ""))

    def test_a_session_given_works_on_that_session_alone(self) -> None:
        self.run_script(SET_VALUE, ["flow", "other", "--session", OTHER_SESSION_ID])
        self.assertEqual(read_values(self.state, OTHER_SESSION_ID), {"flow": "other"})
        self.assertEqual(read_values(self.state, SESSION_ID), {})

    def test_each_unusable_name_session_or_wired_folder_is_refused_and_keeps_nothing(self) -> None:
        without_session = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        cases = [
            (["Not A Name", "value"], self.environ),
            (["flow", "value"], without_session),
            (["flow", "value", "--session", "../escape"], self.environ),
            (["flow", "value"], {SESSION_ID_VARIABLE: SESSION_ID}),
            (["flow", "value"], {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, output, messages = self.run_script(SET_VALUE, argv, environ)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())
        self.assertFalse(self.state.exists())
        self.assertEqual(self.run_script(GET_VALUE, ["Not A Name"])[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()
