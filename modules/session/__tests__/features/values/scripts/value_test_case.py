"""The helpers of the value scripts' tests: the scripts `get` and `set` loaded, and a temporary wired folder whose places file names the state folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Sequence, Tuple

from baseline.features.modules.module_code import import_module_file
from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import PLACES_FILE_NAME
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import places_of
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
VALUES_FOLDER = MODULE_FOLDER / "features" / "values" / "scripts"
SESSION_ID = "session-1"
OTHER_SESSION_ID = "session-2"

# HELPERS ---------------------------------------------------------------- #


def value_script(name: str):
    """Import a script of the feature, inside the module's package."""
    return import_module_file(VALUES_FOLDER / f"{name}.py")


# HELPERS - LOADED FILES ---------------------------------------------------------------- #

GET_VALUE = value_script("get_value")
SET_VALUE = value_script("set_value")

# CORE - TEST CASE ---------------------------------------------------------------- #


class ValueTestCase(unittest.TestCase):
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
