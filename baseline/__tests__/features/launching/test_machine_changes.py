"""Tests of the change to the machine: the block in a shell's startup file, the account's values on Windows with a stand-in for the registry, and taking both back."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import codecs
import os
import stat
import unittest
from pathlib import Path
from typing import Dict, List, Optional
from unittest import mock

from baseline.__tests__.features.launching.launching_test_case import LaunchingTestCase
from baseline.features.launching import machine_changes
from baseline.features.launching.machine import LINUX, MAC, WINDOWS, bin_folder_of
from baseline.features.launching.machine_changes import make_change, planned_change, planned_powershell_changes, take_back_changes
from baseline.features.launching.plain_commands import PlainCommand, powershell_alias, shell_function
from baseline.features.launching.shell_lines import escape_double_quoted
from baseline.features.launching.startup_file import BEGIN_MARKER, END_MARKER, shell_startup_file
from baseline.features.launching.windows_user_values import PATH_NAME, REG_EXPAND_SZ, REG_SZ, Value, Writes
from lib.__tests__.links import make_link

# CONSTANTS ---------------------------------------------------------------- #

ZSH = {"SHELL": "/bin/zsh", "PATH": ""}
DESKTOP = ("BRANDX_HOME", "/wired/bakery")
SECOND_DESKTOP = ("BRANDY_HOME", "/wired/bakery-y")
COMMAND = PlainCommand("brandx", "brandx-bakery")

# A byte that is not UTF-8, both line endings, and no last line break
STRAY_TEXT = b"first\r\n\xff second\nlast"

# CORE - STARTUP FILE TESTS ---------------------------------------------------------------- #


class StartupFileChoiceTest(LaunchingTestCase):
    def test_each_shell_has_its_file(self) -> None:
        zsh_folder = self.base / "zsh"
        for platform, environ, expected in (
            (MAC, {"SHELL": "/bin/zsh"}, self.home / ".zshrc"),
            (LINUX, {"SHELL": "/usr/bin/zsh", "ZDOTDIR": str(zsh_folder)}, zsh_folder / ".zshrc"),
            (LINUX, {"SHELL": "/bin/bash"}, self.home / ".bashrc"),
            (MAC, {"SHELL": "/bin/bash"}, self.home / ".bash_profile"),
            (MAC, {"SHELL": "/bin/fish"}, None),
            (MAC, {}, None),
        ):
            with self.subTest(platform=platform, environ=environ):
                self.assertEqual(shell_startup_file(self.home, platform, environ), expected)

    def test_bash_on_macos_takes_the_first_login_file_that_exists(self) -> None:
        for name in (".profile", ".bash_login"):
            (self.home / name).write_bytes(b"")
            self.assertEqual(shell_startup_file(self.home, MAC, {"SHELL": "bash"}), self.home / name)


class StartupChangeTest(LaunchingTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.file = self.home / ".zshrc"
        self.bin = str(bin_folder_of(self.root))
        self.written_bin = escape_double_quoted(self.bin)

    def plan(self, environ=ZSH, root: Optional[Path] = None, **keywords):
        """Plan the change on the temporary machine."""
        return planned_change(root or self.root, self.machine(), environ, **keywords)

    def change(self, environ=ZSH, root: Optional[Path] = None, **keywords):
        """Plan the change and make it, and give what was planned."""
        planned = self.plan(environ, root, **keywords)
        self.assertEqual(make_change(root or self.root, planned), [])
        return planned

    def take_back(self, root: Optional[Path] = None):
        """Take the change back."""
        return take_back_changes(root or self.root, self.machine(), ZSH)

    def test_a_first_write_adds_one_block_and_a_second_run_changes_nothing(self) -> None:
        self.file.write_bytes(b"first\n")
        planned = self.plan(desktops=[DESKTOP])
        self.assertEqual(self.file.read_bytes(), b"first\n")
        self.assertTrue(planned.needed)
        self.assertEqual(make_change(self.root, planned), [])
        written = self.file.read_bytes()
        self.assertEqual(written.decode().splitlines(), ["first", *planned.lines])
        self.assertIn(self.written_bin, planned.lines[1])
        self.assertIn(DESKTOP[1], planned.lines[2])
        on_path = {**ZSH, "PATH": self.bin}
        again = self.change(on_path, desktops=[DESKTOP])
        self.assertFalse(again.needed)
        self.assertEqual(again.lines, planned.lines)
        self.assertEqual(self.file.read_bytes(), written)

    def test_every_other_byte_stays_and_taking_back_gives_the_same_bytes(self) -> None:
        for content in (STRAY_TEXT, b"", b"\n\n", b"first\r\n"):
            with self.subTest(content=content):
                self.file.write_bytes(content)
                os.chmod(self.file, 0o640)
                self.change()
                self.assertTrue(self.file.read_bytes().startswith(content))
                self.change(desktops=[DESKTOP])
                taken, left = self.take_back()
                self.assertEqual((len(taken), left), (1, []))
                self.assertEqual(self.file.read_bytes(), content)
                if os.name != "nt":
                    self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o640)

    def test_the_block_of_a_file_with_windows_line_breaks_has_none(self) -> None:
        content = b"first\r\nlast\r"
        self.file.write_bytes(content)
        self.change(desktops=[DESKTOP])
        written = self.file.read_bytes()
        self.assertTrue(written.startswith(content))
        self.assertNotIn(b"\r", written[len(content) :])
        self.take_back()
        self.assertEqual(self.file.read_bytes(), content)

    def test_a_link_and_its_target_are_one_file(self) -> None:
        target = self.base / "kept"
        make_link(target, self.file)
        for first, second in ((self.file, target), (target, self.file)):
            with self.subTest(first=first.name):
                target.write_bytes(b"first")
                self.change(startup_file=first)
                planned = self.change(startup_file=second, desktops=[DESKTOP])
                self.assertIn(self.written_bin, target.read_text())
                self.assertIn(DESKTOP[1], target.read_text())
                self.assertEqual(self.plan(startup_file=second, desktops=[DESKTOP]).lines, planned.lines)
                self.take_back()
                self.assertEqual(target.read_bytes(), b"first")

    def test_a_created_file_is_removed_again(self) -> None:
        self.change()
        self.assertTrue(self.file.is_file())
        self.take_back()
        self.assertFalse(self.file.exists())
        self.assertEqual(self.record(), {})

    def test_a_link_is_written_through(self) -> None:
        target = self.base / "kept"
        target.write_bytes(b"first\n")
        make_link(target, self.file)
        self.change()
        self.assertTrue(self.file.is_symlink())
        self.assertIn(self.written_bin.encode(), target.read_bytes())

    def test_a_block_is_replaced_where_it_stands_after_the_engine_moved(self) -> None:
        self.file.write_bytes(b"first\n")
        self.change()
        with self.file.open("ab") as stream:
            stream.write(b"after\n")
        moved = self.base / "moved engine"
        self.root.rename(moved)
        planned = self.change(root=moved)
        lines = self.file.read_bytes().decode().splitlines()
        self.assertEqual(lines, ["first", *planned.lines, "after"])
        self.assertIn(escape_double_quoted(str(bin_folder_of(moved))), planned.lines[1])
        self.assertNotIn(self.written_bin + '"', self.file.read_text())
        self.take_back(moved)
        self.assertEqual(self.file.read_bytes(), b"first\nafter\n")

    def test_a_folder_already_on_the_path_adds_no_path_line(self) -> None:
        environ = {**ZSH, "PATH": self.bin}
        self.assertFalse(self.plan(environ).needed)
        planned = self.change(environ, desktops=[DESKTOP])
        self.assertNotIn(self.written_bin, "".join(planned.lines))
        self.assertIn(DESKTOP[1], "".join(planned.lines))
        self.change(environ)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.record(), {})

    def test_a_given_file_is_used_again_and_takes_the_block_from_the_one_before(self) -> None:
        self.file.write_bytes(b"first")
        self.change()
        other = self.home / "other"
        planned = self.change({**ZSH, "PATH": self.bin}, startup_file=other)
        self.assertIn(self.written_bin, planned.lines[1])
        self.assertEqual(self.file.read_bytes(), b"first")
        self.assertEqual(self.plan().place, str(other))
        self.take_back()
        self.assertFalse(other.exists())

    def test_the_function_of_a_command_is_in_the_block_until_it_is_dropped(self) -> None:
        self.change(commands=[COMMAND])
        self.assertIn(shell_function(COMMAND), self.file.read_text(encoding="utf-8").splitlines())
        self.change()
        self.assertNotIn(shell_function(COMMAND), self.file.read_text(encoding="utf-8"))

    def test_an_unknown_shell_only_gets_the_lines(self) -> None:
        planned = self.change({"SHELL": "/bin/fish"}, desktops=[DESKTOP], commands=[COMMAND])
        self.assertTrue(planned.by_hand and planned.needed)
        self.assertEqual(len(planned.lines), 2)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_an_unknown_shell_needs_nothing_that_the_environment_holds(self) -> None:
        environ = {"SHELL": "/bin/fish", "PATH": self.bin, DESKTOP[0]: DESKTOP[1] + "/"}
        self.assertFalse(self.plan(environ, desktops=[DESKTOP]).needed)
        planned = self.plan(environ, desktops=[DESKTOP, SECOND_DESKTOP])
        self.assertEqual(len(planned.lines), 1)
        self.assertIn(SECOND_DESKTOP[0], planned.lines[0])

    def test_other_lines_that_set_the_variable_are_named_without_their_text(self) -> None:
        self.file.write_bytes(b"# BRANDX_HOME=no\nexport BRANDX_HOME=hush\nBRANDX_HOMER=no\n")
        planned = self.change(desktops=[DESKTOP])
        self.assertEqual(len(planned.others), 1)
        self.assertIn("line 2 ", planned.others[0])
        self.assertNotIn("hush", planned.others[0])
        self.assertEqual(self.plan(desktops=[DESKTOP]).others, planned.others)

    def test_each_pair_has_a_line_in_the_order_given_and_a_dropped_one_goes(self) -> None:
        self.file.write_bytes(b"export BRANDY_HOME=a\nexport BRANDX_HOME=b\n")
        planned = self.change(desktops=[SECOND_DESKTOP, DESKTOP])
        self.assertIn(SECOND_DESKTOP[1], planned.lines[2])
        self.assertIn(DESKTOP[1], planned.lines[3])
        self.assertEqual(len(planned.others), 2)
        self.assertIn(SECOND_DESKTOP[0], planned.others[0])
        dropped = self.change(desktops=[DESKTOP])
        self.assertTrue(dropped.needed)
        self.assertNotIn(SECOND_DESKTOP[1], self.file.read_text())
        self.assertIn(DESKTOP[1], self.file.read_text())

    def test_a_utf16_file_is_left_as_it_is(self) -> None:
        for mark, encoding in ((codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be")):
            with self.subTest(encoding=encoding):
                content = mark + "first\r\n".encode(encoding)
                self.file.write_bytes(content)
                planned = self.plan(desktops=[DESKTOP])
                self.assertIn("UTF-16", planned.problem)
                self.assertEqual(make_change(self.root, planned), [planned.problem])
                self.assertEqual(self.file.read_bytes(), content)

    def test_broken_markers_change_nothing(self) -> None:
        block = f"{BEGIN_MARKER}\n{END_MARKER}\n"
        for content in (f"{BEGIN_MARKER}\nfirst\n", block + block, f"{END_MARKER}\n{BEGIN_MARKER}\n"):
            with self.subTest(content=content):
                self.file.write_text(content)
                planned = self.plan()
                self.assertFalse(planned.needed)
                self.assertTrue(planned.problem)
                self.assertEqual(make_change(self.root, planned), [planned.problem])
                self.assertEqual(self.file.read_text(), content)


# CORE - WINDOWS TESTS ---------------------------------------------------------------- #


class StandInUserValues:
    """The registry's user values, held in a dictionary."""

    def __init__(self) -> None:
        self.values: Dict[str, Value] = {}

    def read(self, name: str) -> Optional[Value]:
        """Give a held value."""
        return self.values.get(name)

    def write(self, writes: Writes) -> None:
        """Hold or drop each value."""
        for name, value in writes.items():
            if value is None:
                del self.values[name]
            else:
                self.values[name] = value


class WindowsChangeTest(LaunchingTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.store = StandInUserValues()
        patcher = mock.patch.object(machine_changes, "UserValues", lambda: self.store)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.bin = str(bin_folder_of(self.root))
        self.old_path = ("%BAKERY%\\bin;C:\\tools\\", REG_EXPAND_SZ)

    def change(self, root: Optional[Path] = None, path: str = "", **keywords):
        """Plan the change on a temporary Windows machine and make it."""
        root = root or self.root
        planned = planned_change(root, self.machine(WINDOWS), {"PATH": path}, **keywords)
        self.assertEqual(make_change(root, planned), [])
        return planned

    def take_back(self, root: Optional[Path] = None):
        """Take the change back."""
        return take_back_changes(root or self.root, self.machine(WINDOWS), {})

    def test_the_folder_and_the_variable_are_added_once_and_taken_back(self) -> None:
        self.store.values[PATH_NAME] = self.old_path
        self.assertTrue(self.change(desktops=[DESKTOP]).needed)
        self.assertEqual(self.store.values[PATH_NAME], (f"{self.old_path[0]};{self.bin}", REG_EXPAND_SZ))
        self.assertEqual(self.store.values[DESKTOP[0]], (DESKTOP[1], REG_SZ))
        self.assertFalse(self.change(desktops=[DESKTOP], path=self.bin).needed)
        taken, left = self.take_back()
        self.assertEqual((len(taken), left), (2, []))
        self.assertEqual(self.store.values, {PATH_NAME: self.old_path})
        self.assertEqual(self.record(), {})

    def change_powershell(self, *files: Path) -> List[bool]:
        """Plan and make the change of these profile scripts, and tell which were needed."""
        changes = planned_powershell_changes(self.root, [str(file) for file in files], [COMMAND])
        self.assertEqual([make_change(self.root, planned) for planned in changes], [[] for _planned in changes])
        return [planned.needed for planned in changes]

    def test_each_powershell_script_has_the_function_until_it_is_dropped_or_taken_back(self) -> None:
        new, old = self.home / "new" / "profile.ps1", self.home / "profile.ps1"
        old.write_bytes(STRAY_TEXT)
        self.assertEqual(self.change_powershell(new, old), [True, True])
        for file in (new, old):
            self.assertIn(powershell_alias(COMMAND).encode(), file.read_bytes().split(b"\n"))
        self.assertEqual(self.change_powershell(new, old), [False, False])
        self.change(desktops=[DESKTOP])
        self.assertEqual(self.change_powershell(old), [False, True])
        self.assertFalse(new.exists())
        taken, left = self.take_back()
        self.assertEqual((len(taken), left), (3, []))
        self.assertEqual(old.read_bytes(), STRAY_TEXT)
        self.assertEqual(self.record(), {})

    def test_two_variables_are_written_one_is_dropped_and_the_rest_is_taken_back(self) -> None:
        self.change(desktops=[DESKTOP, SECOND_DESKTOP])
        self.assertEqual(self.store.values[SECOND_DESKTOP[0]], (SECOND_DESKTOP[1], REG_SZ))
        self.change(desktops=[DESKTOP])
        self.assertNotIn(SECOND_DESKTOP[0], self.store.values)
        self.change(desktops=[DESKTOP, SECOND_DESKTOP])
        taken, left = self.take_back()
        self.assertEqual((len(taken), left), (3, []))
        self.assertEqual(self.store.values, {})

    def test_a_value_that_a_person_set_is_named_as_replaced_without_showing_it(self) -> None:
        self.store.values[DESKTOP[0]] = ("hush", REG_SZ)
        planned = self.change(desktops=[DESKTOP, SECOND_DESKTOP])
        self.assertEqual(len(planned.others), 1)
        self.assertIn(DESKTOP[0], planned.others[0])
        self.assertNotIn("hush", planned.others[0])
        self.assertEqual(self.change(desktops=[(DESKTOP[0], "/wired/new"), SECOND_DESKTOP]).others, [])

    def test_a_folder_that_a_person_added_is_not_noted_or_removed(self) -> None:
        held = (self.bin.upper() + "\\", REG_SZ)
        self.store.values[PATH_NAME] = held
        self.assertFalse(self.change().needed)
        self.assertEqual(self.take_back(), ([], []))
        self.assertEqual(self.store.values[PATH_NAME], held)

    def test_a_folder_on_the_path_by_other_means_is_not_added(self) -> None:
        self.assertFalse(self.change(path=self.bin).needed)
        self.assertEqual(self.store.values, {})

    def test_after_a_move_the_recorded_entry_is_replaced(self) -> None:
        self.store.values[PATH_NAME] = self.old_path
        self.change(desktops=[DESKTOP])
        moved = self.base / "moved engine"
        self.root.rename(moved)
        self.change(moved, desktops=[(DESKTOP[0], "/wired/moved")])
        self.assertEqual(self.store.values[PATH_NAME][0], f"{self.old_path[0]};{bin_folder_of(moved)}")
        self.take_back(moved)
        self.assertEqual(self.store.values, {PATH_NAME: self.old_path})

    def test_a_variable_changed_since_is_left_with_a_line(self) -> None:
        self.change(desktops=[DESKTOP])
        self.store.values[DESKTOP[0]] = ("/by/hand", REG_SZ)
        taken, left = self.take_back()
        self.assertEqual((len(taken), len(left)), (1, 1))
        self.assertEqual(self.store.values, {DESKTOP[0]: ("/by/hand", REG_SZ)})


if __name__ == "__main__":
    unittest.main()
