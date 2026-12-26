"""Tests of what the engine's scripts share in reading their session: the places file, the sessions folder, the profile of the run, the script's module folder and key, and its module's settings."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import profile_parts, write_json, write_stock_profile
from baseline.file_names import ENGINE_ROOT, ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME, PLACES_PATH, PROFILE_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.entry.script_session import (
    ScriptSessionError,
    resolve_script_profile,
    run_profile_folders,
    script_engine_root,
    script_limits,
    script_module_folder,
    script_module_key,
    script_module_settings,
    script_profile,
    script_sessions_folder,
    session_places,
)
from baseline.features.wired_folder.places import places_of
from lib.__tests__.links import make_link
from lib.files.files import render_json_object
from lib.names.names import path_key
from lib.options.limits import ONE_OR_MORE

# CORE - SCRIPT SESSION TESTS ---------------------------------------------------------------- #


class SessionPlacesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.places = places_of(self.root / "profile", self.root / "engine", {})
        self.wired = self.root / "wired"
        (self.wired / PLACES_PATH).parent.mkdir(parents=True)
        (self.wired / PLACES_PATH).write_text(render_json_object(self.places.to_dict()), encoding="utf-8")

    def test_the_places_are_those_of_the_session_wired_folder(self) -> None:
        self.assertEqual(session_places({WIRED_FOLDER_VARIABLE: str(self.wired)}).to_dict(), self.places.to_dict())

    def test_the_sessions_folder_is_the_one_the_places_name(self) -> None:
        self.assertEqual(script_sessions_folder({WIRED_FOLDER_VARIABLE: str(self.wired)}), Path(self.places.sessions_folder))

    def test_no_wired_folder_or_one_without_places_is_refused(self) -> None:
        for environ in ({}, {WIRED_FOLDER_VARIABLE: ""}, {WIRED_FOLDER_VARIABLE: str(self.root)}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    script_sessions_folder(environ)


class RunProfileFoldersTest(unittest.TestCase):
    def test_the_folders_given_win_and_are_made_absolute(self) -> None:
        environ = {PROFILE_FOLDER_VARIABLE: "/session/profile", PROJECT_PROFILE_FOLDER_VARIABLE: "/session/project"}
        self.assertEqual(run_profile_folders(environ, "given", "project"), (os.path.abspath("given"), os.path.abspath("project")))
        self.assertEqual(run_profile_folders(environ, "given"), (os.path.abspath("given"), None))

    def test_without_one_given_the_session_folders_are_used(self) -> None:
        profile, project = os.path.abspath("/session/profile"), os.path.abspath("/session/project")
        environ = {PROFILE_FOLDER_VARIABLE: profile, PROJECT_PROFILE_FOLDER_VARIABLE: project}
        self.assertEqual(run_profile_folders(environ), (profile, project))
        self.assertEqual(run_profile_folders({PROFILE_FOLDER_VARIABLE: profile, PROJECT_PROFILE_FOLDER_VARIABLE: ""}), (profile, None))

    def test_no_profile_is_refused(self) -> None:
        for environ in ({}, {PROFILE_FOLDER_VARIABLE: ""}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    run_profile_folders(environ)


class ScriptModuleTest(unittest.TestCase):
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
        write_json(cls.profile / PROFILE_FILE_NAME, profile_parts([{"path": str(cls.module)}]))
        cls.other = root / "modules" / "pastry"
        write_json(cls.other / MODULE_FILE_NAME, {"name": "pastry"})
        cls.link = root / "baker-link"
        make_link(cls.module, cls.link)
        cls.home = root / "home"
        cls.home.mkdir()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def environ(self, module_folder: Path) -> dict:
        """Give the environment of a script started for the module folder given, in a session of the temporary profile."""
        return {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile), ENGINE_ROOT_VARIABLE: str(self.engine), MODULE_FOLDER_VARIABLE: str(module_folder)}

    def test_the_module_folder_is_the_one_the_script_was_started_for_and_none_is_refused(self) -> None:
        self.assertEqual(script_module_folder({MODULE_FOLDER_VARIABLE: str(self.module)}), str(self.module))
        for environ in ({}, {MODULE_FOLDER_VARIABLE: ""}):
            with self.subTest(environ=environ):
                with self.assertRaises(ScriptSessionError):
                    script_module_folder(environ)
                with self.assertRaises(ScriptSessionError):
                    script_module_key(environ)

    def test_the_module_key_is_the_path_key_of_the_folder_through_a_link_too(self) -> None:
        self.assertEqual(script_module_key({MODULE_FOLDER_VARIABLE: str(self.module)}), path_key(self.module))
        self.assertEqual(script_module_key({MODULE_FOLDER_VARIABLE: str(self.link)}), path_key(self.module))

    def test_the_profile_carries_the_module_folder(self) -> None:
        self.assertEqual(script_profile(self.environ(self.module)).module_folder, str(self.module))

    def test_the_engine_root_is_the_one_given_else_the_session_s_else_the_default(self) -> None:
        environ = {ENGINE_ROOT_VARIABLE: "/session/engine"}
        self.assertEqual(script_engine_root(environ, "/given"), "/given")
        self.assertEqual(script_engine_root(environ), "/session/engine")
        self.assertEqual(script_engine_root({}), ENGINE_ROOT)

    def test_the_resolved_profile_is_the_one_given_else_the_session_s(self) -> None:
        environ = self.environ(self.module)
        for given in (None, str(self.profile)):
            with self.subTest(given=given):
                resolved = resolve_script_profile(environ, str(self.engine), Issues(), given)
                self.assertEqual(Path(resolved.profile.folder).resolve(), self.profile.resolve())
                self.assertEqual([module.key for module in resolved.modules], [path_key(self.engine / "baseline"), path_key(self.module)])

    def test_a_script_gets_the_checked_limits_of_a_group_and_each_problem_is_said_under_its_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            engine, profile = Path(temporary) / "engine", Path(temporary) / "profile"
            write_json(engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
            write_stock_profile(engine, limits={"script_output": {"trays": 4, "racks": 2}})
            write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([]), "limits": {"script_output": {"trays": 0}}})
            resolved = resolve_script_profile(self.environ(self.module), str(engine), Issues(), str(profile))
        messages = io.StringIO()
        with contextlib.redirect_stderr(messages):
            limits = script_limits(resolved, "proofer", "script_output", {"trays": ONE_OR_MORE, "racks": ONE_OR_MORE})
        self.assertEqual(limits, {"trays": 4, "racks": 2})
        self.assertEqual(len(messages.getvalue().splitlines()), 1)
        self.assertTrue(messages.getvalue().startswith("proofer: "))
        self.assertIn("script_output.trays", messages.getvalue())

    def test_no_profile_an_unknown_home_or_a_refused_folder_is_refused(self) -> None:
        session = self.environ(self.module)
        without_profile = {key: value for key, value in session.items() if key != PROFILE_FOLDER_VARIABLE}
        without_home = {key: value for key, value in session.items() if key != "HOME"}
        for environ, given in ((without_profile, None), (without_home, None), (session, str(self.profile.parent / "missing"))):
            with self.subTest(given=given, environ=sorted(environ)):
                with mock.patch("os.path.expanduser", return_value="~"), self.assertRaises(ScriptSessionError):
                    resolve_script_profile(environ, str(self.engine), Issues(), given)

    def test_the_loaded_module_of_the_script_s_folder_gives_its_settings(self) -> None:
        module = script_module_settings(script_profile(self.environ(self.module)), self.environ(self.module))
        self.assertIsInstance(module, LoadedModule)
        self.assertEqual((module.key, Path(module.folder).resolve()), (path_key(self.module), self.module.resolve()))
        self.assertEqual(module.settings["heat"], 180)
        self.assertEqual(script_module_settings(script_profile(self.environ(self.link)), self.environ(self.link)).key, path_key(self.module))

    def test_a_module_the_profile_does_not_load_or_no_profile_is_refused(self) -> None:
        with self.assertRaises(ScriptSessionError) as raised:
            script_module_settings(script_profile(self.environ(self.other)), self.environ(self.other))
        self.assertIn(str(self.other), str(raised.exception))
        environ = {key: value for key, value in self.environ(self.module).items() if key != PROFILE_FOLDER_VARIABLE}
        with self.assertRaises(ScriptSessionError):
            script_profile(environ)


if __name__ == "__main__":
    unittest.main()
