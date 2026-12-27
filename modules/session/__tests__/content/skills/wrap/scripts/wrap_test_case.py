"""The helpers of the wrap scripts' tests: a temporary wired folder with a session's state, and a runner that runs a script's main in this process."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, profile_parts, write_json, write_stock_profile
from baseline.__tests__.features.entry.scripts.temporary_git import git_environment
from baseline.features.modules.module_code import import_module_file
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import places_of
from baseline.file_names import ENGINE_VERSION_FILE_NAME, PLACES_PATH, PROFILE_FILE_NAME
from lib.files.files import render_json_object
from lib.names.names import path_key
from lib.options.settings_file import TRANSCRIPT_READER_KEY
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SKILLS_FOLDER = MODULE_FOLDER / "content" / "skills"

notes = import_module_file(SKILLS_FOLDER / "idle-wrap" / "scripts" / "notes.py")
wrap_state = import_module_file(SKILLS_FOLDER / "wrap" / "scripts" / "wrap_state.py")
session_origin = import_module_file(MODULE_FOLDER / "features" / "values" / "session_origin.py")
wrap_settings = import_module_file(MODULE_FOLDER / "features" / "wrap" / "wrap_settings.py")

# CONSTANTS ---------------------------------------------------------------- #

SESSION = "sess1"
MODULE_KEY = path_key(MODULE_FOLDER)
READER = MODULE_FOLDER / "__fixtures__" / "features" / "idle_wrap" / "reader.py"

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
        self.places = places = places_of(profile, self.engine, {MODULE_KEY: MODULE_FOLDER})
        self.sessions = Path(places.sessions_folder)
        self.wired = self.root / "wired"
        write(self.wired / PLACES_PATH, render_json_object(places.to_dict()))
        self.session_folder = make_session_folder(self.sessions, SESSION)
        self.work = self.root / "work"
        self.work.mkdir()
        home = self.root / "home"
        home.mkdir()
        self.environ = {"HOME": str(home), WIRED_FOLDER_VARIABLE: str(self.wired), MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER), SESSION_ID_VARIABLE: SESSION}
        self.git_environment = git_environment(self.root)
        patcher = mock.patch.dict(os.environ, self.git_environment)
        patcher.start()
        self.addCleanup(patcher.stop)
        current = os.getcwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, current)

    def write_settings(self, **values) -> None:
        """Write the wrap's settings file into the wired folder, with the given values over working ones."""
        settings = {wrap_settings.IN_USE_HOURS: 1, wrap_settings.LEFTOVER_PATTERNS: [], TRANSCRIPT_READER_KEY: str(READER), **values}
        write_json(self.wired / self.places.wired_module_file(MODULE_KEY, wrap_settings.SETTINGS_FILE_NAME), settings)

    def write_transcript(self, entries, worker_entries=(), folder: str = "") -> Path:
        """Write the session's transcript, that of one worker, and the session's origin, which names the first one and the folder where the session started."""
        transcript = self.root / "transcripts" / "session.jsonl"
        for path, lines in ((transcript, entries), (transcript.with_suffix("") / "workers" / "helper.jsonl", worker_entries)):
            write(path, "".join(json.dumps(line) + "\n" for line in lines))
        session_origin.write_origin(self.session_folder, session_origin.SessionOrigin(folder or str(self.work), str(transcript)))
        return transcript

    def run_script(self, script, argv, environ=None, stdin_text: str = ""):
        """Run a script's main in this process, giving its exit code, standard output, and standard error."""
        out, error = io.StringIO(), io.StringIO()
        arguments = {"stdin": io.StringIO(stdin_text)} if script is notes else {}
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = script.main(argv, self.environ if environ is None else environ, **arguments)
        return code, out.getvalue(), error.getvalue()
