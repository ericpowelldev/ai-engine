"""Tests of the launcher files: their names, their texts, the record, and the entry on the machine's path that the first one adds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_program
from baseline.launching.__tests__.launching_test_case import FakeWindowsShell, LaunchingTestCase
from baseline.launching.launch_facts import LaunchFacts
from baseline.launching.launcher_texts import CMD_SUFFIX, launch_words
from baseline.launching.launchers import (
    LAUNCHERS_KEY,
    remove_all_launchers,
    remove_launchers_of_gone_profiles,
    remove_profile_launchers,
    write_profile_launchers,
)
from baseline.launching.path_entry import PATH_KEY, WINDOWS, bin_folder_of, path_block
from baseline.profiles.known import add_known_profile

# CONSTANTS ---------------------------------------------------------------- #

BASH = shutil.which("bash")
FACTS = {"brandx": LaunchFacts("brandx-agent", "BRANDX_HOME"), "brandy": LaunchFacts("brandy-agent", "BRANDY_HOME")}

# Prints each argument it is given on a line of its own.
ECHO_SCRIPT = '#!/usr/bin/env bash\nfor word in "$@"; do printf "%s\\n" "$word"; done\n'

# CORE - LAUNCHERS TESTS ---------------------------------------------------------------- #


class LaunchersTestCase(LaunchingTestCase):
    """Each test also has a temporary folder of programs as the whole of `PATH`."""

    def setUp(self) -> None:
        super().setUp()
        self.programs = self.base / "programs"
        self.programs.mkdir()
        patcher = mock.patch.dict(os.environ, {"PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.bin = bin_folder_of(self.root)

    def profile(self, folder_name: str) -> Path:
        """Make an empty profile folder."""
        folder = self.base / "profiles" / folder_name
        folder.mkdir(parents=True)
        return folder

    def write(self, folder: Path, name: str, brands=("brandx",), platform: str = "mac") -> list:
        """Write the launchers of a profile on the temporary machine."""
        return write_profile_launchers(self.root, folder, name, list(brands), FACTS, self.machine(platform))


class TestWritingLaunchers(LaunchersTestCase):
    """Writing the launchers of a profile."""

    def test_each_brand_with_launch_facts_gets_an_executable_launcher(self) -> None:
        folder = self.profile("bakery")
        lines = self.write(folder, "bakery", ("brandx", "brandz"))
        launcher = self.bin / "brandx-bakery"
        self.assertTrue(os.access(launcher, os.X_OK))
        self.assertEqual(stat.S_IMODE(launcher.stat().st_mode) & 0o111, 0o111)
        self.assertFalse((self.bin / "brandz-bakery").exists())
        self.assertEqual(len(lines), 1)
        self.assertIn("brandz", lines[0])
        entry = self.record()[LAUNCHERS_KEY]["brandx-bakery"]
        self.assertEqual((entry["profile"], entry["brand"]), (str(folder), "brandx"))

    def test_the_first_launcher_adds_the_entry_on_the_path_once(self) -> None:
        self.write(self.profile("bakery"), "bakery")
        self.write(self.profile("catering"), "catering")
        text = (self.home / ".zshrc").read_text()
        self.assertEqual(text.count(path_block(str(self.bin))), 1)
        self.assertIn(PATH_KEY, self.record())

    def test_no_launcher_adds_no_entry_on_the_path(self) -> None:
        self.write(self.profile("bakery"), "bakery", ("brandz",))
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertNotIn(PATH_KEY, self.record())

    def test_a_launcher_makes_the_launch_call_with_its_arguments(self) -> None:
        self.root = self.base / 'engine "$HOME" `x`'
        self.bin = bin_folder_of(self.root)
        script = self.root / "baseline" / "scripts" / "run.sh"
        script.parent.mkdir(parents=True)
        script.write_text(ECHO_SCRIPT)
        folder = self.profile("shop $1 'a' \"b\"")
        self.write(folder, "bakery")
        result = subprocess.run(
            [BASH, str(self.bin / "brandx-bakery"), "two words", "$HOME"],
            capture_output=True, text=True, timeout=30, check=True,
            env={"HOME": str(self.home), "PATH": os.path.dirname(BASH)},
        )
        expected = launch_words(self.root, folder, "brandx")[1:] + ["two words", "$HOME"]
        self.assertEqual(result.stdout.splitlines(), expected)

    def test_windows_gets_a_batch_file_too_and_the_user_path_entry(self) -> None:
        self.windows = FakeWindowsShell("String", r"C:\tools")
        self.write(self.profile("bakery"), "bakery", platform=WINDOWS)
        batch = (self.bin / ("brandx-bakery" + CMD_SUFFIX)).read_bytes()
        self.assertTrue(batch.endswith(b"\r\n"))
        self.assertNotIn(b"\n", batch.replace(b"\r\n", b""))
        self.assertIn(b"%*", batch)
        self.assertIn("brandx-bakery" + CMD_SUFFIX, self.record()[LAUNCHERS_KEY])
        self.assertIn(str(self.bin).replace("/", "\\"), self.windows.value)
        self.assertFalse((self.home / ".zshrc").exists())

    def test_writing_again_changes_nothing(self) -> None:
        folder = self.profile("bakery")
        self.write(folder, "bakery")
        launcher = self.bin / "brandx-bakery"
        before = (launcher.read_bytes(), self.record(), (self.home / ".zshrc").read_text())
        self.assertEqual(self.write(folder, "bakery"), [])
        self.assertEqual((launcher.read_bytes(), self.record(), (self.home / ".zshrc").read_text()), before)


class TestLaunchersThatAreRefused(LaunchersTestCase):
    """A launcher that is not written."""

    def test_a_second_known_profile_with_a_taken_name_gets_none(self) -> None:
        first, second = self.profile("one"), self.profile("two")
        add_known_profile(self.root, "bakery", first)
        add_known_profile(self.root, "bakery", second)
        self.write(first, "bakery")
        launcher = (self.bin / "brandx-bakery").read_bytes()
        lines = self.write(second, "bakery")
        self.assertEqual(len(lines), 1)
        self.assertIn(str(first), lines[0])
        self.assertEqual((self.bin / "brandx-bakery").read_bytes(), launcher)
        self.assertEqual(self.record()[LAUNCHERS_KEY]["brandx-bakery"]["profile"], str(first))

    def test_a_launcher_of_another_profile_is_not_written_over(self) -> None:
        first, second = self.profile("one"), self.profile("two")
        self.write(first, "bakery")
        lines = self.write(second, "bakery")
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.record()[LAUNCHERS_KEY]["brandx-bakery"]["profile"], str(first))

    def test_a_name_of_a_bad_form_gets_none_with_the_reason(self) -> None:
        lines = self.write(self.profile("shop"), "Bakery Shop")
        self.assertEqual(len(lines), 1)
        self.assertIn("profile name", lines[0])
        self.assertFalse(self.bin.exists() and any(self.bin.iterdir()))
        self.assertFalse((self.home / ".zshrc").exists())

    def test_a_name_that_would_shadow_a_program_gets_none(self) -> None:
        program = self.programs / "brandx-bakery"
        write_program(program, "#!/bin/sh\n")
        lines = self.write(self.profile("bakery"), "bakery")
        self.assertEqual(len(lines), 1)
        self.assertIn(str(program), lines[0])
        self.assertFalse((self.bin / "brandx-bakery").exists())

    def test_a_file_the_record_does_not_list_is_left_alone(self) -> None:
        self.bin.mkdir(parents=True)
        own = self.bin / "brandx-bakery"
        own.write_text("mine\n")
        lines = self.write(self.profile("bakery"), "bakery")
        self.assertEqual(len(lines), 1)
        self.assertEqual(own.read_text(), "mine\n")
        self.assertNotIn("brandx-bakery", self.record()[LAUNCHERS_KEY])


class TestRemovingLaunchers(LaunchersTestCase):
    """Removing launchers through the record."""

    def test_a_brand_the_profile_no_longer_has_loses_its_launcher(self) -> None:
        folder = self.profile("bakery")
        self.write(folder, "bakery", ("brandx", "brandy"))
        self.assertEqual(self.write(folder, "bakery", ("brandy",)), [])
        self.assertFalse((self.bin / "brandx-bakery").exists())
        self.assertEqual(list(self.record()[LAUNCHERS_KEY]), ["brandy-bakery"])

    def test_a_changed_launcher_stays_in_place_with_a_line(self) -> None:
        folder = self.profile("bakery")
        self.write(folder, "bakery")
        (self.bin / "brandx-bakery").write_text("changed\n")
        lines = self.write(folder, "bakery", ())
        self.assertEqual(len(lines), 1)
        self.assertEqual((self.bin / "brandx-bakery").read_text(), "changed\n")
        self.assertEqual(self.record()[LAUNCHERS_KEY], {})

    def test_the_launchers_of_a_profile_whose_folder_is_gone_are_removed_with_one_line(self) -> None:
        gone, kept = self.profile("gone"), self.profile("kept")
        self.write(gone, "old", ("brandx", "brandy"))
        self.write(kept, "kept")
        shutil.rmtree(gone)
        lines = remove_launchers_of_gone_profiles(self.root)
        self.assertEqual(len(lines), 1)
        self.assertIn(str(gone), lines[0])
        self.assertEqual(sorted(path.name for path in self.bin.iterdir()), ["brandx-kept"])
        self.assertEqual(list(self.record()[LAUNCHERS_KEY]), ["brandx-kept"])
        self.assertEqual(remove_launchers_of_gone_profiles(self.root), [])

    def test_writing_a_profile_removes_those_of_gone_profiles_first(self) -> None:
        gone = self.profile("gone")
        self.write(gone, "old")
        shutil.rmtree(gone)
        lines = self.write(self.profile("bakery"), "bakery")
        self.assertEqual(len(lines), 1)
        self.assertFalse((self.bin / "brandx-old").exists())

    def test_one_profile_or_every_launcher_can_be_removed(self) -> None:
        first, second = self.profile("one"), self.profile("two")
        self.write(first, "one")
        self.write(second, "two")
        self.assertEqual(remove_profile_launchers(self.root, first), [])
        self.assertEqual(list(self.record()[LAUNCHERS_KEY]), ["brandx-two"])
        self.assertEqual(remove_all_launchers(self.root), [])
        self.assertEqual(list(self.bin.iterdir()), [])
        self.assertEqual(self.record()[LAUNCHERS_KEY], {})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
