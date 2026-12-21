"""Tests of registering every profile under a folder, in a temporary engine root and a temporary home: which profiles are found, which are wired with launchers, and the one line per profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import unittest
from pathlib import Path
from typing import List

from baseline.file_names import LOCAL_FOLDER_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.launching.path_entry import bin_folder_of
from baseline.profiles.known import list_known_profiles
from baseline.scripts import register
from baseline.scripts.__tests__.temporary_engine_case import BRAND, TemporaryEngineTestCase
from lib.names.names import launcher_name

# CORE - REGISTER TESTS ---------------------------------------------------------------- #


class RegisterTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.tree = self.base / "work"
        self.bakery = self.make_profile(self.tree / "profiles" / "bakery", {"name": "bakery", "brands": [BRAND]})
        self.project_profile = self.make_profile(self.tree / "projects" / "shop" / PROJECT_PROFILE_FOLDER_NAME, {})
        self.make_profile(self.bakery / LOCAL_FOLDER_NAME / "copies" / "old", {"name": "old", "brands": [BRAND]})

    def register(self, folder: Path) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = register.main([str(folder)], environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def known(self) -> List[tuple]:
        """List the known profiles as (name, path)."""
        return [(entry.name, entry.path) for entry in list_known_profiles(self.engine)[0]]

    def test_each_profile_under_the_folder_is_known_and_one_with_brands_is_wired_with_its_launcher(self) -> None:
        code, lines, stderr = self.register(self.tree)
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(sorted(self.known()), [("bakery", str(self.bakery)), ("shop", str(self.project_profile))])
        self.assertEqual(len(lines), 2)
        self.assertTrue(self.wired_folder(self.bakery, "bakery").is_dir())
        self.assertTrue((bin_folder_of(self.engine) / launcher_name(BRAND, "bakery")).is_file())
        self.assertFalse((self.project_profile / LOCAL_FOLDER_NAME).exists())
        [bakery_line] = [line for line in lines if str(self.bakery) in line]
        self.assertIn(launcher_name(BRAND, "bakery"), bakery_line)

    def test_the_folder_itself_is_a_profile_when_it_has_a_profile_file(self) -> None:
        code, lines, _stderr = self.register(self.bakery)
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.known(), [("bakery", str(self.bakery))])

    def test_an_unreadable_profile_file_is_skipped_with_its_line_and_the_rest_go_on(self) -> None:
        (self.project_profile / PROFILE_FILE_NAME).write_text("{ not json", encoding="utf-8")
        code, lines, _stderr = self.register(self.tree)
        self.assertEqual(code, 0)
        self.assertEqual(self.known(), [("bakery", str(self.bakery))])
        self.assertTrue(any("skipped" in line and str(self.project_profile) in line for line in lines))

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
