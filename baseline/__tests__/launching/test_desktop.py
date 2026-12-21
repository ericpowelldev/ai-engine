"""Tests of the desktop-app setting: set from the launch facts, recorded by brand, and undone."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import platform
import unittest
from pathlib import Path

from baseline.__tests__.launching.launching_test_case import FakeWindowsShell, LaunchingTestCase
from baseline.file_names import LAUNCH_FACTS_FILE_NAME, LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.launching.desktop import (
    DESKTOP_KEY,
    DesktopRefusal,
    clear_desktop_settings,
    desktop_block,
    set_desktop_setting,
)
from baseline.launching.launch_facts import DesktopFacts
from baseline.launching.path_entry import WINDOWS
from baseline.scripts import desktop as desktop_script
from baseline.scripts.desktop import set_for_profile
from baseline.wired_folder.location import wired_folder_of

# CONSTANTS ---------------------------------------------------------------- #

DESKTOP = DesktopFacts("BRANDX_APP_HOME", "the BrandX app")

# CORE - DESKTOP TESTS ---------------------------------------------------------------- #


class DesktopTestCase(LaunchingTestCase):
    """Each test has profile folders with a wired folder each."""

    def wired(self, profile_name: str) -> Path:
        """Make a profile folder and give its wired folder for the made-up brand."""
        profile = self.base / "profiles" / profile_name
        folder = wired_folder_of(profile, "brandx", profile_name)
        folder.mkdir(parents=True)
        return folder

    def point(self, profile_name: str, platform: str = "mac", desktop: DesktopFacts = DESKTOP, brand: str = "brandx") -> str:
        """Point the made-up brand's desktop app at a profile's wired folder."""
        folder = self.wired(profile_name)
        return set_desktop_setting(self.root, brand, desktop, folder.parents[3], folder, self.machine(platform))


class TestOnStartupFile(DesktopTestCase):
    """The setting as a block in the startup file."""

    def test_setting_writes_the_block_and_records_it_by_brand(self) -> None:
        message = self.point("bakery")
        folder = wired_folder_of(self.base / "profiles" / "bakery", "brandx", "bakery")
        self.assertIn(desktop_block(DESKTOP.variable, str(folder)), (self.home / ".zshrc").read_text())
        self.assertIn(DESKTOP.app_label, message)
        entry = self.record()[DESKTOP_KEY]["brandx"]
        self.assertEqual((entry["variable"], entry["wired_folder"]), (DESKTOP.variable, str(folder)))

    def test_setting_again_replaces_the_block(self) -> None:
        self.point("bakery")
        self.point("catering")
        text = (self.home / ".zshrc").read_text()
        self.assertEqual(text.count(DESKTOP.variable), 1)
        self.assertIn("catering", text)

    def test_clearing_gives_back_the_startup_file(self) -> None:
        file = self.home / ".zshrc"
        file.write_text("export EDITOR=vi")
        self.point("bakery")
        lines = clear_desktop_settings(self.root, "brandx", self.windows)
        self.assertEqual(file.read_text(), "export EDITOR=vi")
        self.assertEqual(self.record()[DESKTOP_KEY], {})
        self.assertIn(DESKTOP.app_label, lines[-1])

    def test_clearing_one_brand_keeps_the_other(self) -> None:
        self.point("bakery")
        self.point("catering", desktop=DesktopFacts("BRANDY_APP_HOME", ""), brand="brandy")
        clear_desktop_settings(self.root, "brandy", self.windows)
        text = (self.home / ".zshrc").read_text()
        self.assertIn(DESKTOP.variable, text)
        self.assertNotIn("BRANDY_APP_HOME", text)
        self.assertEqual(list(self.record()[DESKTOP_KEY]), ["brandx"])
        clear_desktop_settings(self.root, None, self.windows)
        self.assertFalse((self.home / ".zshrc").exists())

    def test_clearing_with_nothing_recorded_changes_nothing(self) -> None:
        self.assertEqual(len(clear_desktop_settings(self.root, "brandx", self.windows)), 1)
        self.assertFalse((self.home / ".zshrc").exists())

    def test_facts_with_no_variable_are_refused(self) -> None:
        with self.assertRaises(DesktopRefusal):
            self.point("bakery", desktop=DesktopFacts("", "the app"))
        self.assertEqual(self.record(), {})
        self.assertFalse((self.home / ".zshrc").exists())

    def test_an_unreadable_record_is_refused(self) -> None:
        record_file = self.root / LOCAL_FOLDER_NAME / RECORD_FILE_NAME
        record_file.parent.mkdir()
        record_file.write_text("[")
        with self.assertRaises(DesktopRefusal):
            self.point("bakery")
        self.assertFalse((self.home / ".zshrc").exists())


class TestOnWindows(DesktopTestCase):
    """The setting as a user variable of Windows, through a fake shell."""

    def test_the_value_from_before_is_kept_across_settings_and_restored(self) -> None:
        self.windows = FakeWindowsShell(variables={DESKTOP.variable: "C:\\before"})
        self.point("bakery", WINDOWS)
        self.point("catering", WINDOWS)
        self.assertTrue(self.windows.variables[DESKTOP.variable].endswith("catering"))
        clear_desktop_settings(self.root, "brandx", self.windows)
        self.assertEqual(self.windows.variables[DESKTOP.variable], "C:\\before")
        self.assertFalse((self.home / ".zshrc").exists())

    def test_a_variable_unset_before_is_unset_again(self) -> None:
        self.point("bakery", WINDOWS)
        clear_desktop_settings(self.root, None, self.windows)
        self.assertNotIn(DESKTOP.variable, self.windows.variables)


class TestSettingForAProfile(DesktopTestCase):
    """The script's setting for a profile, from the launch facts in its wired folder."""

    def profile_with_facts(self, name: str, facts) -> Path:
        """Make a profile named in its file, with launch facts in its wired folder when some are given."""
        folder = self.wired(name)
        profile = folder.parents[3]
        (profile / "profile.json").write_text(json.dumps({"name": name}))
        if facts is not None:
            (folder / LAUNCH_FACTS_FILE_NAME).write_text(json.dumps(facts))
        return profile

    def test_the_facts_of_the_wired_folder_are_used(self) -> None:
        facts = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME", "desktop": {"variable": DESKTOP.variable}}
        profile = self.profile_with_facts("bakery", facts)
        set_for_profile(self.root, profile, "brandx", self.machine())
        expected = wired_folder_of(profile, "brandx", "bakery")
        self.assertEqual(self.record()[DESKTOP_KEY]["brandx"]["wired_folder"], str(expected))

    @unittest.skipIf(platform.system() == "Windows", "the script reaches the real Windows shell there")
    def test_the_script_sets_the_setting_in_the_engine_root_given(self) -> None:
        facts = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME", "desktop": {"variable": DESKTOP.variable}}
        profile = self.profile_with_facts("bakery", facts)
        with contextlib.redirect_stdout(io.StringIO()):
            desktop_script.main(["set", "--profile", str(profile), "--brand", "brandx", "--home", str(self.home)], engine_root=str(self.root))
        self.assertIn("brandx", self.record()[DESKTOP_KEY])

    def test_missing_or_unusable_facts_are_refused(self) -> None:
        for index, facts in enumerate((None, {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME"}, {"program": ""})):
            with self.subTest(facts=facts):
                profile = self.profile_with_facts(f"bakery{index}", facts)
                with self.assertRaises(DesktopRefusal):
                    set_for_profile(self.root, profile, "brandx", self.machine())
                self.assertFalse((self.home / ".zshrc").exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
