"""Tests of registering every profile under a folder, in a temporary engine root and a temporary home: which profiles are found, which are wired with launchers, and the one line per profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import write_json
from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, TemporaryEngineTestCase
from baseline.file_names import LOCAL_FOLDER_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.features.launching.launchers import path_lines
from baseline.features.launching.machine import bin_folder_of
from baseline.features.profiles.known import list_known_profiles
from baseline.features.entry.scripts import register
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from lib.names.names import launcher_name

# CORE - REGISTER TESTS ---------------------------------------------------------------- #


class RegisterTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.tree = self.base / "work"
        self.bakery = self.make_profile(self.tree / "profiles" / "bakery", {"name": "bakery"})
        self.project_profile = self.make_profile(self.tree / "projects" / "shop" / PROJECT_PROFILE_FOLDER_NAME, {})
        self.make_profile(self.bakery / LOCAL_FOLDER_NAME / "copies" / "old", {"name": "old"})

    def register(self, folder: Path) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = register.main([str(folder)], environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def known(self) -> List[str]:
        """List the paths of the known profiles."""
        return [entry.path for entry in list_known_profiles(self.engine)[0]]

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            register.parse_arguments(["--fol", "x"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {register.SCRIPT_NAME}"))

    def test_each_profile_under_the_folder_is_known_and_all_but_a_projects_are_wired_with_their_launcher(self) -> None:
        code, lines, stderr = self.register(self.tree)
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(sorted(self.known()), sorted([str(self.bakery), str(self.project_profile)]))
        self.assertEqual(len(lines), 4)
        self.assertTrue(self.wired_folder(self.bakery).is_dir())
        self.assertTrue((bin_folder_of(self.engine) / launcher_name(BRAND, "bakery")).is_file())
        self.assertFalse((self.project_profile / LOCAL_FOLDER_NAME).exists())
        [bakery_line] = [line for line in lines if str(self.bakery) in line]
        self.assertIn(launcher_name(BRAND, "bakery"), bakery_line)

    def test_register_prints_the_path_lines_once_when_a_profile_gets_a_launcher(self) -> None:
        self.make_profile(self.tree / "profiles" / "catering", {"name": "catering"})
        code, lines, stderr = self.register(self.tree)
        self.assertEqual((code, stderr), (0, ""))
        intro = path_lines(bin_folder_of(self.engine), self.machine().platform, os.environ.get("PATH", ""))[0]
        self.assertEqual(lines.count(intro), 1)
        self.assertFalse((self.home / ".zshrc").exists())

    def test_the_folder_itself_is_a_profile_when_it_has_a_profile_file(self) -> None:
        code, lines, _stderr = self.register(self.bakery)
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 3)
        self.assertEqual(self.known(), [str(self.bakery)])

    def test_an_unreadable_profile_file_is_skipped_with_its_line_and_the_rest_go_on(self) -> None:
        (self.project_profile / PROFILE_FILE_NAME).write_text("{ not json", encoding="utf-8")
        code, lines, _stderr = self.register(self.tree)
        self.assertEqual(code, 0)
        self.assertEqual(self.known(), [str(self.bakery)])
        self.assertTrue(any("skipped" in line and str(self.project_profile) in line for line in lines))

    def test_each_env_that_no_file_states_is_added_with_no_value_and_a_stated_value_never_changes(self) -> None:
        envs = {"OVEN": {"description": "The oven."}, "KEY": {"description": "Its key.", "secret": True}, "KEPT": {"description": "Stays."}}
        write_json(self.base / "till" / "module.json", {"name": "till", "envs": envs})
        parts = {"name": "bakery", "modules": {"till": "../../../till"}, "load_order": ["...", "till"], "configuration": {"till": {"enabled": "{{ENV:ON}}"}}}
        self.make_profile(self.bakery, parts)
        file = self.bakery / LOCAL_FOLDER_NAME / "env.json"
        write_json(file, {"envs": {"KEPT": "as it was"}})
        code, lines, _stderr = self.register(self.bakery)
        written = json.loads(file.read_text(encoding="utf-8"))
        self.assertEqual((code, written), (0, {"envs": {"KEPT": "as it was", "ON": None, "OVEN": None}, "secrets": {"KEY": None}}))
        self.assertTrue(any("env OVEN is not set" in line and "The oven." in line for line in lines))
        self.assertFalse(any("KEPT" in line for line in lines))
        self.assertTrue(any(f"run {register.SCRIPT_NAME} again" in line for line in lines))
        self.register(self.bakery)
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), written)

    def test_a_projects_profile_gets_its_own_names_only(self) -> None:
        write_json(self.base / "till" / "module.json", {"name": "till", "envs": {"OVEN": {"description": "The oven."}}})
        self.make_profile(self.project_profile, {"modules": {"till": "../../../../till"}, "load_order": ["...", "till"]})
        self.register(self.project_profile)
        file = self.project_profile / LOCAL_FOLDER_NAME / "env.json"
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"envs": {"OVEN": None}})

    def test_the_envs_of_a_name_and_description_are_added_and_those_of_a_projects_extends_are_not(self) -> None:
        self.make_profile(self.project_profile, {"name": "{{ENV:SHOP}}", "description": "Work of {{ENV:OWNER}}.", "extends": "{{ENV:IGNORED}}"})
        self.register(self.project_profile)
        file = self.project_profile / LOCAL_FOLDER_NAME / "env.json"
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"envs": {"OWNER": None, "SHOP": None}})

    def test_the_engines_own_profiles_are_left_out_unless_the_folder_given_is_inside_the_engine(self) -> None:
        example = self.make_profile(self.engine / "examples" / "stall", {"name": "stall"})
        code, _lines, stderr = self.register(self.base)
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(sorted(self.known()), sorted([str(self.bakery), str(self.project_profile)]))
        self.register(example.parent)
        self.assertIn(str(example), self.known())

    def test_a_folder_without_a_profile_registers_nothing(self) -> None:
        empty = self.base / "empty"
        empty.mkdir()
        for folder in (empty, self.base / "missing"):
            with self.subTest(folder=folder.name):
                code, lines, stderr = self.register(folder)
                self.assertEqual((code, lines), (1, []))
                self.assertTrue(stderr)
        self.assertEqual(self.known(), [])


if __name__ == "__main__":
    unittest.main()
