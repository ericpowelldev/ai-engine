"""Tests of the script `unwire`, in a temporary engine root and a temporary home: one profile's wired folders and launchers, one brand of them, and everything, which leaves the engine's `.local/` holding only the list of known profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import refuse_windows_shell
from baseline.file_names import KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRED_FOLDER_NAME
from baseline.launching.desktop import DESKTOP_KEY, set_desktop_setting
from baseline.launching.launch_facts import DesktopFacts
from baseline.launching.path_entry import PATH_KEY, bin_folder_of, load_record
from baseline.profiles.known import list_known_profiles
from baseline.scripts import unwire, wire
from baseline.scripts.__tests__.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS, TemporaryEngineTestCase
from lib.names.names import launcher_name

# CONSTANTS ---------------------------------------------------------------- #

DESKTOP = DesktopFacts("BRANDX_APP_HOME", "the BrandX app")

# CORE - UNWIRE SCRIPT TESTS ---------------------------------------------------------------- #


class UnwireScriptTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.bakery = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery", "brands": [BRAND]})
        self.catering = self.make_profile(self.base / "profiles" / "catering", {"name": "catering", "brands": [BRAND]})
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
        """Run the script on the temporary engine with a Windows shell that no test may reach."""
        return self.quietly(unwire.main, list(words), engine_root=str(self.engine), run=refuse_windows_shell)

    def launcher(self, profile_name: str) -> Path:
        """Give the launcher file of a profile for the brand."""
        return bin_folder_of(self.engine) / launcher_name(BRAND, profile_name)

    def wired_folders(self, profile: Path) -> List[Path]:
        """List the wired folders left under a profile, as `<brand>/<name>/`."""
        return sorted(path for path in (profile / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME).glob("*/*"))

    def known_names(self) -> List[str]:
        """List the names of the known profiles."""
        return [entry.name for entry in list_known_profiles(self.engine)[0]]

    def test_one_profile_loses_its_wired_folders_and_launchers_and_the_rest_stays(self) -> None:
        code, lines, _stderr = self.unwire("--profile", str(self.bakery))
        self.assertEqual(code, 0)
        self.assertTrue(lines and all(line.startswith("removed ") for line in lines))
        self.assertEqual(self.wired_folders(self.bakery), [])
        self.assertFalse(self.launcher("bakery").exists())
        self.assertTrue(self.wired_folder(self.catering, "catering").is_dir())
        self.assertTrue(self.launcher("catering").is_file())
        self.assertTrue(load_record(self.engine)[0].get(PATH_KEY))
        self.assertEqual(sorted(self.known_names()), ["bakery", "catering"])

    def test_one_profile_takes_back_the_desktop_setting_that_points_at_it_and_no_other(self) -> None:
        set_desktop_setting(self.engine, BRAND, DESKTOP, self.bakery, self.wired_folder(self.bakery, "bakery"), self.machine())
        startup = self.home / ".zshrc"
        self.assertEqual(self.unwire("--profile", str(self.catering))[0], 0)
        self.assertIn(DESKTOP.variable, startup.read_text(encoding="utf-8"))
        self.assertEqual(self.unwire("--profile", str(self.bakery))[0], 0)
        self.assertNotIn(DESKTOP.variable, startup.read_text(encoding="utf-8") if startup.exists() else "")
        self.assertNotIn(BRAND, load_record(self.engine)[0].get(DESKTOP_KEY, {}))

    def test_a_named_brand_unwires_only_that_brand_of_the_profile(self) -> None:
        code, _lines, _stderr = self.unwire("--profile", str(self.bakery), "--brand", BRAND_WITHOUT_FACTS)
        self.assertEqual(code, 0)
        self.assertFalse(self.wired_folder(self.bakery, "bakery", BRAND_WITHOUT_FACTS).exists())
        self.assertTrue(self.wired_folder(self.bakery, "bakery").is_dir())
        self.assertTrue(self.wired_folder(self.bakery, "shop").is_dir())
        self.assertTrue(self.launcher("bakery").is_file())

    def test_unwiring_a_profile_with_a_project_profile_removes_the_projects_wired_folder_and_leaves_its_files(self) -> None:
        project_folder = self.project.parent
        snapshot = {path: path.read_bytes() for path in project_folder.rglob("*") if path.is_file()}
        self.assertTrue(self.wired_folder(self.bakery, "shop").is_dir())
        self.assertEqual(self.unwire("--profile", str(self.bakery))[0], 0)
        self.assertFalse(self.wired_folder(self.bakery, "shop").exists())
        self.assertEqual({path: path.read_bytes() for path in project_folder.rglob("*") if path.is_file()}, snapshot)

    def test_everything_leaves_only_the_known_profiles_and_takes_back_the_home_folder_lines(self) -> None:
        wired = self.wired_folder(self.bakery, "bakery")
        set_desktop_setting(self.engine, BRAND, DESKTOP, self.bakery, wired, self.machine())
        startup = self.home / ".zshrc"
        self.assertIn(DESKTOP.variable, startup.read_text(encoding="utf-8"))
        code, _lines, _stderr = self.unwire("--all")
        self.assertEqual(code, 0)
        for profile in (self.bakery, self.catering):
            self.assertEqual(self.wired_folders(profile), [])
        self.assertEqual(os.listdir(self.engine / LOCAL_FOLDER_NAME), [KNOWN_PROFILES_FILE_NAME])
        self.assertEqual(sorted(self.known_names()), ["bakery", "catering"])
        startup_text = startup.read_text(encoding="utf-8") if startup.exists() else ""
        self.assertNotIn(DESKTOP.variable, startup_text)
        self.assertNotIn(str(bin_folder_of(self.engine)), startup_text)


class UnwireRefusalTest(TemporaryEngineTestCase):
    def unwire(self, *words: str) -> tuple:
        """Run the script on the temporary engine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = unwire.main(list(words), engine_root=str(self.engine), run=refuse_windows_shell)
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
            unwire.main(["--all", "--brand", BRAND], engine_root=str(self.engine), run=refuse_windows_shell)


if __name__ == "__main__":
    unittest.main()
