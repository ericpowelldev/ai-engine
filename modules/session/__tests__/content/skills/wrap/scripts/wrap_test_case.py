"""The helpers of the wrap scripts' tests: a temporary wired folder with a session's state, and a runner that runs a script's main in this process."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, profile_parts, write_json, write_stock_profile
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_VERSION_FILE_NAME, PLACES_PATH, PROFILE_FILE_NAME
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SKILLS_FOLDER = MODULE_FOLDER / "content" / "skills"

notes = import_module_file(SKILLS_FOLDER / "idle-wrap" / "scripts" / "notes.py")
wrap_state = import_module_file(SKILLS_FOLDER / "wrap" / "scripts" / "wrap_state.py")

# CONSTANTS ---------------------------------------------------------------- #

SESSION = "sess1"

# HELPERS ---------------------------------------------------------------- #


def write(path: Path, text: str = "text") -> Path:
    """Write a file, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# CORE - TEST CASE ---------------------------------------------------------------- #


class WrapTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        profile = self.root / "profile"
        self.engine = self.root / "engine"
        self.engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        write_stock_profile(self.engine)
        write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([])})
        places = places_of(profile, self.engine, {})
        self.sessions = Path(places.sessions_folder)
        self.wired = self.root / "wired"
        write(self.wired / PLACES_PATH, render_json_object(places.to_dict()))
        self.session_folder = make_session_folder(self.sessions, SESSION)
        self.work = self.root / "work"
        self.work.mkdir()
        home = self.root / "home"
        home.mkdir()
        self.environ = {"HOME": str(home), WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION}
        current = os.getcwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, current)

    def run_script(self, script, argv, environ=None, stdin_text: str = ""):
        """Run a script's main in this process, giving its exit code, standard output, and standard error."""
        out, error = io.StringIO(), io.StringIO()
        arguments = {"stdin": io.StringIO(stdin_text)} if script is notes else {}
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = script.main(argv, self.environ if environ is None else environ, **arguments)
        return code, out.getvalue(), error.getvalue()
