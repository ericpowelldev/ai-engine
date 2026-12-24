"""Helpers of the tests of the flow scripts: the imported scripts and a base class with a temporary wired folder and a runner of a script's main."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import PLACES_PATH
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from lib.names.names import path_key
from lib.sessions.flow import DEFAULT_FLOW
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "flows" / "scripts"
SESSION_ID = "session-1"
MODULE_KEY = path_key(MODULE_FOLDER)
ROUTED_FLOWS = ["bake", "order", "seedSwap"]

# VARIABLES ---------------------------------------------------------------- #

SELECT_FLOW = import_module_file(SCRIPTS_FOLDER / "select_flow.py")
CURRENT_FLOW = import_module_file(SCRIPTS_FOLDER / "current_flow.py")
SESSION_FLOW = import_module_file(SCRIPTS_FOLDER.parent / "session_flow.py")

# CORE - BASE CLASS ---------------------------------------------------------------- #


class FlowScriptCase(unittest.TestCase):
    """A test case with a temporary wired folder, its sessions folder, and the environment of a session in it."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.wired = root / "wired"
        places = places_of(root / "profile", root / "engine", {MODULE_KEY: MODULE_FOLDER})
        write_json(self.wired / PLACES_PATH, places.to_dict())
        self.wired_module = places.wired_module_folder(MODULE_KEY)
        self.sessions = Path(places.sessions_folder)
        self.environ = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER), WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}
        self.set_starting_flow(DEFAULT_FLOW)

    def set_starting_flow(self, flow: str) -> None:
        """Write this module's settings file in the temporary wired folder, with the starting flow and the routed flows."""
        write_json(self.wired / self.wired_module / "flows.json", {"starting_flow": flow, "flows": ROUTED_FLOWS})

    def run_script(self, script, argv: Sequence[str], environ: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
        """Run a script's main and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = script.main(list(argv), self.environ if environ is None else environ)
        return code, output.getvalue(), messages.getvalue()
