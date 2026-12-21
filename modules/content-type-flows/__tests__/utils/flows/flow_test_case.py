"""Helpers of the tests of the flow scripts: the loaded scripts and a base class with a temporary wired folder and a runner of a script's main."""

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
from baseline.file_names import PLACES_FILE_NAME
from baseline.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.wired_folder.places import places_of
from lib.files.python_file import load_python_file
from lib.names.names import path_key
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

FLOWS_FOLDER = Path(__file__).resolve().parents[3] / "utils" / "flows"
SESSION_ID = "session-1"
MODULE_FOLDER = FLOWS_FOLDER.parents[1]
MODULE_KEY = path_key(MODULE_FOLDER)

# HELPERS ---------------------------------------------------------------- #


def flow_script(name: str):
    """Load a script of the flows folder by its path."""
    return load_python_file(FLOWS_FOLDER / f"{name}.py", f"content_type_flows_{name}")


# VARIABLES ---------------------------------------------------------------- #

SELECT_FLOW = flow_script("select_flow")
CURRENT_FLOW = flow_script("current_flow")

# CORE - BASE CLASS ---------------------------------------------------------------- #


class FlowScriptCase(unittest.TestCase):
    """A test case with a temporary wired folder, its state folder, and the environment of a session in it."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.wired = root / "wired"
        places = places_of(root / "profile", root / "engine", {MODULE_KEY: MODULE_FOLDER})
        write_json(self.wired / PLACES_FILE_NAME, places.to_dict())
        self.state = Path(places.state_folder)
        self.environ = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER), WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}

    def run_script(self, script, argv: Sequence[str], environ: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
        """Run a script's main and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = script.main(list(argv), self.environ if environ is None else environ)
        return code, output.getvalue(), messages.getvalue()
