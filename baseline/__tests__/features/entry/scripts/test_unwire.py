"""Tests of the script `unwire`, in a temporary engine root and a temporary home: one profile's wired folders and launchers, one brand of them, and everything, which leaves the engine's `.local/` holding only the list of known profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS, TemporaryEngineTestCase
from baseline.file_names import KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, PROJECTS_FOLDER_NAME, AI_FOLDER_NAME
from baseline.features.launching.machine import bin_folder_of
from baseline.features.launching.machine_changes import make_change, planned_change
from baseline.features.profiles.known import list_known_profiles
from baseline.features.entry.scripts import unwire, wire
from lib.names.names import launcher_name

# CORE - UNWIRE SCRIPT TESTS ---------------------------------------------------------------- #


class UnwireScriptTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.bakery = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery"})
        self.catering = self.make_profile(self.base / "profiles" / "catering", {"name": "catering"})
        self.project = self.make_profile(self.base / "projects" / "shop" / PROJECT_PROFILE_FOLDER_NAME, {"name": "shop"})
        for words in (
            ["--profile", str(self.bakery), "--brand", BRAND],
            ["--profile", str(self.bakery), "--brand", BRAND, "--project-profile", str(self.project)],
            ["--profile", str(self.bakery), "--brand", BRAND_WITHOUT_FACTS],
            ["--profile", str(self.catering), "--brand", BRAND],
        ):
            self.quietly(wire.main, words, environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())

    def quietly(self, function, *arguments, **keywords) -> tuple:
        """Call a script's main, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = function(*arguments, **keywords)
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def unwire(self, *words: str) -> tuple:
        """Run the script on the temporary engine and the temporary machine."""
        return self.quietly(unwire.main, list(words), engine_root=str(self.engine), machine=self.machine())

    def launcher(self, profile_name: str) -> Path:
        """Give the launcher file of a profile for the brand."""
        return bin_folder_of(self.engine) / launcher_name(BRAND, profile_name)

    def wired_folders(self, profile: Path) -> List[Path]:
        """List every path left under the profile's own wired folders and its projects' folders."""
        local = profile / LOCAL_FOLDER_NAME
        return sorted(path for root in (AI_FOLDER_NAME, PROJECTS_FOLDER_NAME) for path in (local / root).rglob("*"))

    def known_paths(self) -> List[str]:
        """List the paths of the known profiles."""
        return [entry.path for entry in list_known_profiles(self.engine)[0]]

    def test_one_profile_loses_its_wired_folders_and_launchers_and_the_rest_stays(self) -> None:
        code, lines, _stderr = self.unwire("--profile", str(self.bakery))
        self.assertEqual(code, 0)
        self.assertTrue(lines and all(line.startswith("removed ") for line in lines))
        self.assertEqual(self.wired_folders(self.bakery), [])
        self.assertFalse(self.launcher("bakery").exists())
        self.assertTrue(self.wired_folder(self.catering).is_dir())
        self.assertTrue(self.launcher("catering").is_file())
        self.assertEqual(sorted(self.known_paths()), sorted([str(self.bakery), str(self.catering)]))

    def test_a_named_brand_unwires_only_that_brand_of_the_profile(self) -> None:
        code, _lines, _stderr = self.unwire("--profile", str(self.bakery), "--brand", BRAND_WITHOUT_FACTS)
        self.assertEqual(code, 0)
        self.assertFalse(self.wired_folder(self.bakery, BRAND_WITHOUT_FACTS).exists())
        self.assertTrue(self.wired_folder(self.bakery).is_dir())
        self.assertTrue(self.wired_folder(self.bakery, project_profile=self.project).is_dir())
        self.assertTrue(self.launcher("bakery").is_file())

    def test_unwiring_a_profile_with_a_project_profile_removes_the_projects_wired_folder_and_leaves_its_files(self) -> None:
        project_folder = self.project.parent
        snapshot = {path: path.read_bytes() for path in project_folder.rglob("*") if path.is_file()}
        self.assertTrue(self.wired_folder(self.bakery, project_profile=self.project).is_dir())
        self.assertEqual(self.unwire("--profile", str(self.bakery))[0], 0)
        self.assertFalse(self.wired_folder(self.bakery, project_profile=self.project).exists())
        self.assertFalse((self.bakery / LOCAL_FOLDER_NAME / PROJECTS_FOLDER_NAME).exists())
        self.assertEqual({path: path.read_bytes() for path in project_folder.rglob("*") if path.is_file()}, snapshot)

    def put_on_path(self) -> Path:
        """Make the change to the temporary machine in a startup file that holds a line already, and give the file."""
        startup_file = self.home / "startup"
        startup_file.write_bytes(b"greet")
        planned = planned_change(self.engine, self.machine(), dict(os.environ), startup_file=startup_file)
        self.assertEqual(make_change(self.engine, planned), [])
        return startup_file

    def test_one_profile_leaves_the_change_to_the_machine(self) -> None:
        startup_file = self.put_on_path()
        changed = startup_file.read_bytes()
        self.assertEqual(self.unwire("--profile", str(self.bakery))[0], 0)
        self.assertEqual(startup_file.read_bytes(), changed)

    def test_everything_takes_back_the_change_to_the_machine(self) -> None:
        startup_file = self.put_on_path()
        code, lines, _stderr = self.unwire("--all")
        self.assertEqual(code, 0)
        self.assertTrue(any(line.startswith("removed ") and str(startup_file) in line for line in lines))
        self.assertEqual(startup_file.read_bytes(), b"greet")
        self.assertEqual(os.listdir(self.engine / LOCAL_FOLDER_NAME), [KNOWN_PROFILES_FILE_NAME])

    def test_everything_leaves_only_the_known_profiles(self) -> None:
        code, _lines, _stderr = self.unwire("--all")
        self.assertEqual(code, 0)
        for profile in (self.bakery, self.catering):
            self.assertEqual(self.wired_folders(profile), [])
        self.assertEqual(os.listdir(self.engine / LOCAL_FOLDER_NAME), [KNOWN_PROFILES_FILE_NAME])
        self.assertEqual(sorted(self.known_paths()), sorted([str(self.bakery), str(self.catering)]))

class UnwireRefusalTest(TemporaryEngineTestCase):
    def unwire(self, *words: str) -> tuple:
        """Run the script on the temporary engine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = unwire.main(list(words), engine_root=str(self.engine))
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def test_a_missing_folder_or_a_brand_that_cannot_be_one_is_refused(self) -> None:
        profile = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery"})
        for words in (["--profile", str(self.base / "missing")], ["--profile", str(profile), "--brand", "../x"]):
            with self.subTest(words=words):
                code, lines, stderr = self.unwire(*words)
                self.assertEqual((code, lines), (1, []))
                self.assertTrue(stderr)

    def test_a_brand_without_a_profile_is_a_usage_error(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            unwire.main(["--all", "--brand", BRAND], engine_root=str(self.engine))


if __name__ == "__main__":
    unittest.main()
