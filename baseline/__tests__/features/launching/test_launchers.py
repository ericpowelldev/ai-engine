"""Tests of the launcher files: their names, their texts, the record, and the lines that put their folder on the path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import profile_parts, write_agent_module, write_json, write_program
from baseline.__tests__.features.launching.launching_test_case import LaunchingTestCase
from baseline.file_names import LOCAL_FOLDER_NAME, PROFILE_FILE_NAME, RECORD_FILE_NAME
from baseline.features.launching.launch_facts import LaunchFacts
from baseline.features.launching.launcher_texts import CMD_SUFFIX, SHELL_PYTHON_COMMAND, WINDOWS_PYTHON_COMMAND, launch_words, launcher_texts, windows_shell_text
from baseline.features.launching.launchers import (
    LAUNCHERS_KEY,
    POSIX_PATH_INTRO,
    WINDOWS_PATH_INTRO,
    launcher_clash_line,
    path_lines,
    read_record,
    remove_all_launchers,
    remove_launchers_of_gone_profiles,
    remove_profile_launchers,
    write_profile_launchers,
    write_record,
)
from baseline.features.launching.machine import WINDOWS, bin_folder_of
from baseline.features.launching.shell_lines import escape_double_quoted, shell_word
from baseline.features.profiles.known import add_known_profile
from lib.names.names import launcher_name
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

FACTS = {"brandx": LaunchFacts("brandx-agent", "BRANDX_HOME"), "brandy": LaunchFacts("brandy-agent", "BRANDY_HOME")}

# Prints each argument it is given on a line of its own.
ECHO_SCRIPT = 'import sys\nfor word in sys.argv[1:]:\n    print(word)\n'

# Starts the Python that runs the tests, as python3 on the launcher's path.
PYTHON_WRAPPER = '#!/bin/sh\nexec "{python}" "$@"\n'

# CORE - LAUNCHERS TESTS ---------------------------------------------------------------- #


class LaunchersTestCase(LaunchingTestCase):
    """Each test also has a temporary folder of programs as the whole of `PATH`."""

    def setUp(self) -> None:
        super().setUp()
        self.programs = self.base / "programs"
        self.programs.mkdir()
        self.path_before = os.environ.get("PATH", "")
        patcher = mock.patch.dict(os.environ, {"PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.bin = bin_folder_of(self.root)

    def profile(self, folder_name: str) -> Path:
        """Make an empty profile folder."""
        folder = self.base / "profiles" / folder_name
        folder.mkdir(parents=True)
        return folder

    def load_agent(self, folder: Path, name: str, brand: str) -> None:
        """Write a profile with a name that loads the agent module of a brand."""
        write_json(folder / PROFILE_FILE_NAME, {"name": name, **profile_parts([{"path": str(write_agent_module(self.base / "modules", brand))}])})

    def write(self, folder: Path, name: str, brands=("brandx",), platform: str = "mac") -> list:
        """Write the launchers of a profile on the temporary machine."""
        return write_profile_launchers(self.root, folder, name, list(brands), FACTS, self.machine(platform))


class TestWritingLaunchers(LaunchersTestCase):
    """Writing the launchers of a profile."""

    def posix_shell(self) -> str:
        """Give the path of a POSIX shell, and skip the test on a machine without one."""
        shell = shutil.which("sh", path=os.defpath + os.pathsep + self.path_before)
        if shell is None:
            self.skipTest("no POSIX shell on this machine")
        return shell

    def test_each_brand_with_launch_facts_gets_an_executable_launcher(self) -> None:
        folder = self.profile("bakery")
        lines = self.write(folder, "bakery", ("brandx", "brandz"))
        launcher = self.bin / "brandx-bakery"
        self.assertTrue(os.access(launcher, os.X_OK))
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(launcher.stat().st_mode) & 0o111, 0o111)
        self.assertFalse((self.bin / "brandz-bakery").exists())
        self.assertEqual(len(lines), 1)
        self.assertIn("brandz", lines[0])
        entry = self.record()[LAUNCHERS_KEY]["brandx-bakery"]
        self.assertEqual((entry["profile"], entry["brand"]), (str(folder), "brandx"))

    def test_writing_launchers_writes_no_startup_file_and_records_no_path(self) -> None:
        self.write(self.profile("bakery"), "bakery")
        self.write(self.profile("catering"), "catering")
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertNotIn("path", self.record())

    def test_the_launch_call_names_the_program(self) -> None:
        words = launch_words(Path("/e"), Path("/p"), "brandx", "brandx-agent")
        self.assertIn("--program", words)
        position = words.index("--program")
        self.assertEqual(words[position + 1], "brandx-agent")
        self.assertLess(position + 1, words.index("--"))

    def test_the_path_lines_are_given_only_when_the_path_lacks_the_folder(self) -> None:
        mac = path_lines(self.bin, "mac", str(self.programs))
        self.assertEqual(mac[0], POSIX_PATH_INTRO)
        self.assertIn(escape_double_quoted(str(self.bin)), mac[1])
        self.assertTrue(mac[1].startswith("export PATH="))
        windows = path_lines(self.bin, WINDOWS, str(self.programs))
        self.assertEqual(windows[0], WINDOWS_PATH_INTRO)
        self.assertIn(str(self.bin), windows[1])
        self.assertEqual(path_lines(self.bin, "mac", os.pathsep.join([str(self.programs), str(self.bin)])), [])

    def test_a_launcher_makes_the_launch_call_with_its_arguments(self) -> None:
        shell = self.posix_shell()
        # Windows allows no quote in a folder's name
        quote = "" if os.name == "nt" else '"'
        self.root = self.base / f"engine {quote}$HOME{quote} `x`"
        self.bin = bin_folder_of(self.root)
        script = self.root / ENTRY_SCRIPT_FILE_NAME
        script.parent.mkdir(parents=True)
        script.write_text(ECHO_SCRIPT)
        write_program(self.programs / SHELL_PYTHON_COMMAND, PYTHON_WRAPPER.format(python=sys.executable))
        folder = self.profile(f"shop $1 'a' {quote}b{quote}")
        self.write(folder, "bakery")
        result = subprocess.run(
            [shell, str(self.bin / "brandx-bakery"), "two words", "$HOME"],
            capture_output=True, text=True, timeout=30, check=True,
            env={"HOME": str(self.home), "PATH": str(self.programs)},
        )
        expected = launch_words(self.root, folder, "brandx", FACTS["brandx"].program)[1:] + ["two words", "$HOME"]
        self.assertEqual(result.stdout.splitlines(), expected)
        self.assertNotIn("bash", (self.bin / "brandx-bakery").read_text())

    def test_the_windows_shell_launcher_starts_the_given_python_and_falls_back_when_it_is_gone(self) -> None:
        shell = self.posix_shell()
        script = self.base / "echo.py"
        script.write_text(ECHO_SCRIPT)
        write_program(self.programs / SHELL_PYTHON_COMMAND, '#!/bin/sh\necho fallback\n')
        launcher = self.base / "launcher"
        for python, expected in ((sys.executable, ["two words", "$HOME"]), (str(self.base / "gone"), ["fallback"])):
            with self.subTest(python=python):
                launcher.write_bytes(windows_shell_text([str(script)], python).encode("utf-8"))
                result = subprocess.run([shell, str(launcher), "two words", "$HOME"], capture_output=True, text=True, timeout=30, check=True)
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_only_the_shell_launcher_of_windows_names_the_python_that_wires(self) -> None:
        for platform, named in ((WINDOWS, True), ("mac", False)):
            with self.subTest(platform=platform):
                text = launcher_texts(platform, "shop", self.root, self.base, "brandx", "agent")["shop"]
                self.assertEqual(shell_word(sys.executable) in text, named)

    def test_windows_gets_a_batch_file_too_and_no_user_path(self) -> None:
        self.write(self.profile("bakery"), "bakery", platform=WINDOWS)
        batch = (self.bin / ("brandx-bakery" + CMD_SUFFIX)).read_bytes()
        self.assertTrue(batch.endswith(b"\r\n"))
        self.assertNotIn(b"\n", batch.replace(b"\r\n", b""))
        self.assertIn(b"%*", batch)
        self.assertIn(WINDOWS_PYTHON_COMMAND.encode(), batch)
        self.assertIn(ENTRY_SCRIPT_FILE_NAME.encode(), batch)
        self.assertNotIn(b"bash", batch.lower())
        self.assertIn("brandx-bakery" + CMD_SUFFIX, self.record()[LAUNCHERS_KEY])
        self.assertFalse((self.home / ".zshrc").exists())

    def test_writing_again_changes_nothing(self) -> None:
        folder = self.profile("bakery")
        self.write(folder, "bakery")
        launcher = self.bin / "brandx-bakery"
        before = (launcher.read_bytes(), self.record())
        self.assertEqual(self.write(folder, "bakery"), [])
        self.assertEqual((launcher.read_bytes(), self.record()), before)


class TestLaunchersThatAreRefused(LaunchersTestCase):
    """A launcher that is not written."""

    def test_a_profile_known_second_whose_launcher_name_is_taken_gets_none_with_one_line_naming_both_folders(self) -> None:
        first, second = self.profile("one"), self.profile("two")
        for folder in (first, second):
            self.load_agent(folder, "bakery", "brandx")
        add_known_profile(self.root, first)
        add_known_profile(self.root, second)
        self.write(first, "bakery")
        launcher = (self.bin / launcher_name("brandx", "bakery")).read_bytes()
        lines = self.write(second, "bakery")
        self.assertEqual(lines, [launcher_clash_line(str(first), str(second), launcher_name("brandx", "bakery"), "brandx")])
        self.assertEqual((self.bin / launcher_name("brandx", "bakery")).read_bytes(), launcher)
        self.assertEqual(self.record()[LAUNCHERS_KEY][launcher_name("brandx", "bakery")]["profile"], str(first))

    def test_a_name_another_known_profile_has_for_another_brand_keeps_its_launcher(self) -> None:
        first, second = self.profile("one"), self.profile("two")
        self.load_agent(first, "bakery", "brandy")
        self.load_agent(second, "bakery", "brandx")
        add_known_profile(self.root, first)
        add_known_profile(self.root, second)
        lines = self.write(second, "bakery", ("brandx",))
        self.assertEqual(lines, [])
        self.assertTrue((self.bin / launcher_name("brandx", "bakery")).is_file())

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


@unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "folder modes do not stop this process")
class TestFailedWrites(LaunchersTestCase):
    """A folder that cannot be written gives a line and leaves the record true."""

    def lock(self, folder: Path) -> None:
        """Make a folder read-only until the test ends."""
        os.chmod(folder, 0o500)
        self.addCleanup(os.chmod, folder, 0o700)

    def test_a_launcher_folder_that_cannot_be_written_gives_a_line_and_records_nothing(self) -> None:
        self.bin.mkdir(parents=True)
        self.lock(self.bin)
        lines = self.write(self.profile("bakery"), "bakery")
        self.assertEqual(len(lines), 1)
        self.assertIn("was not written", lines[0])
        self.assertEqual(self.record()[LAUNCHERS_KEY], {})
        self.assertEqual(list(self.bin.iterdir()), [])

    def test_a_launcher_that_cannot_be_removed_keeps_its_entry(self) -> None:
        self.write(self.profile("bakery"), "bakery")
        self.lock(self.bin)
        lines = remove_all_launchers(self.root)
        self.assertEqual(len(lines), 1)
        self.assertIn("was not removed", lines[0])
        self.assertEqual(list(self.record()[LAUNCHERS_KEY]), ["brandx-bakery"])
        self.assertTrue((self.bin / "brandx-bakery").exists())

    def test_a_record_that_cannot_be_written_gives_its_line(self) -> None:
        self.write(self.profile("bakery"), "bakery")
        self.lock(self.bin.parent)
        lines = remove_all_launchers(self.root)
        self.assertEqual(len(lines), 1)
        self.assertIn("record of launchers could not be written", lines[0])


class TestRecord(LaunchingTestCase):
    """The record of the launchers."""

    def test_no_record_reads_as_empty(self) -> None:
        self.assertEqual(read_record(self.root), {})

    def test_a_written_record_reads_back_and_is_replaced_whole(self) -> None:
        write_record(self.root, {"a": 1, "b": {"c": [1, 2]}})
        self.assertEqual(read_record(self.root), {"a": 1, "b": {"c": [1, 2]}})
        write_record(self.root, {"d": True})
        self.assertEqual(read_record(self.root), {"d": True})

    def test_an_unreadable_record_raises(self) -> None:
        (self.root / LOCAL_FOLDER_NAME).mkdir()
        (self.root / LOCAL_FOLDER_NAME / RECORD_FILE_NAME).write_text("[1]", encoding="utf-8")
        with self.assertRaises(ValueError):
            read_record(self.root)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
