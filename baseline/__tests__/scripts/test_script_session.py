"""Tests of what the engine's scripts share in reading their session: the places file, the state folder, the profile of the run, the script's entry name, and its module's settings under that name."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json, write_stock_profile
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PLACES_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, ENTRY_NAME_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import (
    ScriptSessionError,
    entry_settings,
    run_profile_folders,
    script_entry_name,
    script_profile,
    session_places,
    session_state_folder,
)
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

# CORE - SCRIPT SESSION TESTS ---------------------------------------------------------------- #


class SessionPlacesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.places = places_of(self.root / "profile", self.root / "engine", {})
        self.wired = self.root / "wired"
        self.wired.mkdir()
        (self.wired / PLACES_FILE_NAME).write_text(render_json_object(self.places.to_dict()), encoding="utf-8")

    def test_the_wired_folder_given_wins_over_the_session_one(self) -> None:
        environ = {WIRED_FOLDER_VARIABLE: str(self.root / "elsewhere")}
        self.assertEqual(session_places(environ, str(self.wired)).to_dict(), self.places.to_dict())
        self.assertEqual(session_places({WIRED_FOLDER_VARIABLE: str(self.wired)}).to_dict(), self.places.to_dict())

    def test_the_state_folder_is_the_one_the_places_name(self) -> None:
        self.assertEqual(session_state_folder({WIRED_FOLDER_VARIABLE: str(self.wired)}), Path(self.places.state_folder))

    def test_no_wired_folder_or_one_without_places_is_refused(self) -> None:
        for environ in ({}, {WIRED_FOLDER_VARIABLE: ""}, {WIRED_FOLDER_VARIABLE: str(self.root)}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    session_state_folder(environ)


class RunProfileFoldersTest(unittest.TestCase):
    def test_the_folders_given_win_and_are_made_absolute(self) -> None:
        environ = {PROFILE_FOLDER_VARIABLE: "/session/profile", PROJECT_PROFILE_FOLDER_VARIABLE: "/session/project"}
        self.assertEqual(run_profile_folders(environ, "given", "project"), (os.path.abspath("given"), os.path.abspath("project")))
        self.assertEqual(run_profile_folders(environ, "given"), (os.path.abspath("given"), None))

    def test_without_one_given_the_session_folders_are_used(self) -> None:
        environ = {PROFILE_FOLDER_VARIABLE: "/session/profile", PROJECT_PROFILE_FOLDER_VARIABLE: "/session/project"}
        self.assertEqual(run_profile_folders(environ), ("/session/profile", "/session/project"))
        self.assertEqual(run_profile_folders({PROFILE_FOLDER_VARIABLE: "/session/profile", PROJECT_PROFILE_FOLDER_VARIABLE: ""}), ("/session/profile", None))

    def test_no_profile_is_refused(self) -> None:
        for environ in ({}, {PROFILE_FOLDER_VARIABLE: ""}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    run_profile_folders(environ)


class ScriptEntryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(cls._temp.name))
        cls.engine = root / "engine"
        write_json(cls.engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
        write_stock_profile(cls.engine)
        cls.module = root / "modules" / "baker"
        write_json(cls.module / MODULE_FILE_NAME, {"name": "baker", "options": {"heat": 180}})
        cls.profile = root / "profiles" / "bakery"
        write_json(cls.profile / PROFILE_FILE_NAME, {"brands": ["brandx"]})
        write_json(cls.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(cls.module)}]})
        cls.home = root / "home"
        cls.home.mkdir()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def environ(self, entry_name: str) -> dict:
        """Give the environment of a script started under the entry name given, in a session of the temporary profile."""
        return {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile), ENGINE_ROOT_VARIABLE: str(self.engine), ENTRY_NAME_VARIABLE: entry_name}

    def test_the_entry_name_is_the_one_the_script_was_started_under_and_none_is_refused(self) -> None:
        self.assertEqual(script_entry_name({ENTRY_NAME_VARIABLE: path_key(self.module)}), path_key(self.module))
        for environ in ({}, {ENTRY_NAME_VARIABLE: ""}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    script_entry_name(environ)

    def test_the_module_loaded_under_the_entry_name_gives_its_settings(self) -> None:
        module, resolved = entry_settings(script_profile(self.environ(path_key(self.module))))
        self.assertEqual((module.name, Path(module.folder).resolve()), (path_key(self.module), self.module.resolve()))
        self.assertEqual(module.settings["heat"], 180)
        self.assertIn(module, resolved.modules)

    def test_the_module_is_found_under_the_key_of_its_folder(self) -> None:
        module, _resolved = entry_settings(script_profile(self.environ(path_key(self.module))))
        self.assertEqual(module.name, path_key(self.module))
        self.assertNotEqual(module.name, self.module.name)

    def test_an_entry_name_that_the_profile_does_not_load_or_no_profile_is_refused(self) -> None:
        with self.assertRaises(ScriptSessionError):
            entry_settings(script_profile(self.environ("oven")))
        environ = {key: value for key, value in self.environ(path_key(self.module)).items() if key != PROFILE_FOLDER_VARIABLE}
        with self.assertRaises(ScriptSessionError):
            script_profile(environ)


if __name__ == "__main__":
    unittest.main()
