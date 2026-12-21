"""Tests of the entry on the machine's path: the marked block in a startup file, the Windows user path, and the record."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import stat
import subprocess
import unittest
from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.launching import startup_file, windows_path
from baseline.launching.__tests__.launching_test_case import FakeWindowsShell, LaunchingTestCase
from baseline.launching.path_entry import (
    CREATED_KEY,
    LINUX,
    NAMED_BY_USER_KIND,
    PATH_KEY,
    STARTUP_FILE_KIND,
    USER_PATH_KIND,
    WINDOWS,
    add_path_entry,
    bin_folder_of,
    path_block,
    remove_path_entry,
    remove_startup_entry,
    startup_entry,
)

# CORE - PATH ENTRY TESTS ---------------------------------------------------------------- #


class TestStartupFile(LaunchingTestCase):
    """The marked block in a startup file."""

    def test_a_block_appended_to_a_missing_file_is_removed_with_the_file(self) -> None:
        file = self.home / ".zshrc"
        appended = startup_file.append_block(file, "# mark\nexport A=1")
        self.assertEqual(file.read_text(), "# mark\nexport A=1\n")
        self.assertEqual(startup_file.remove_block(file, appended, created=True), startup_file.REMOVED)
        self.assertFalse(file.exists())

    def test_an_empty_file_that_was_there_stays_empty(self) -> None:
        file = self.home / ".zshrc"
        file.write_text("")
        entry = startup_entry(file, "# mark\nexport A=1")
        self.assertFalse(entry[CREATED_KEY])
        self.assertEqual(remove_startup_entry(entry), [])
        self.assertEqual((file.exists(), file.read_text()), (True, ""))

    def test_removal_gives_back_the_file_byte_for_byte(self) -> None:
        file = self.home / ".zshrc"
        before = b"alias x=y\r\n# stray \xff byte\nno final newline"
        file.write_bytes(before)
        appended = startup_file.append_block(file, "# mark\nexport A=1")
        self.assertIn(b"\n\n# mark", file.read_bytes())
        startup_file.remove_block(file, appended, created=False)
        self.assertEqual(file.read_bytes(), before)

    def test_a_linked_file_is_changed_through_its_link_with_its_mode_kept(self) -> None:
        target = self.base / "dotfiles" / "zshrc"
        target.parent.mkdir()
        target.write_text("export B=2\n")
        target.chmod(0o600)
        link = self.home / ".zshrc"
        link.symlink_to(target)
        appended = startup_file.append_block(link, "# mark")
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_text(), "export B=2\n\n# mark\n")
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        startup_file.remove_block(link, appended, created=False)
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_text(), "export B=2\n")

    def test_an_edited_block_or_a_missing_file_is_left_alone(self) -> None:
        file = self.home / ".zshrc"
        appended = startup_file.append_block(file, "# mark\nexport A=1")
        file.write_text("# mark\nexport A=2\n")
        self.assertEqual(startup_file.remove_block(file, appended, created=True), startup_file.EDITED)
        self.assertEqual(file.read_text(), "# mark\nexport A=2\n")
        file.unlink()
        self.assertEqual(startup_file.remove_block(file, appended, created=True), startup_file.GONE)


class TestPathEntryInStartupFile(LaunchingTestCase):
    """The entry on the path on macOS and Linux."""

    def test_the_entry_is_added_once_and_recorded(self) -> None:
        file = self.home / ".zshrc"
        file.write_text("export EDITOR=vi\n")
        self.assertEqual(add_path_entry(self.root, self.machine()), [])
        once = file.read_text()
        self.assertEqual(add_path_entry(self.root, self.machine()), [])
        self.assertEqual(file.read_text(), once)
        self.assertIn(path_block(str(bin_folder_of(self.root))), once)
        entry = self.record()[PATH_KEY]
        self.assertEqual((entry["kind"], entry["file"]), (STARTUP_FILE_KIND, str(file)))

    def test_removal_gives_back_the_startup_file_and_clears_the_record(self) -> None:
        file = self.home / ".zshrc"
        file.write_text("export EDITOR=vi")
        add_path_entry(self.root, self.machine())
        self.assertEqual(remove_path_entry(self.root, self.windows), [])
        self.assertEqual(file.read_text(), "export EDITOR=vi")
        self.assertNotIn(PATH_KEY, self.record())

    def test_a_shell_reading_the_entry_gets_the_folder_last_on_its_path(self) -> None:
        self.root = self.base / 'engine "$HOME" `x`'
        self.root.mkdir()
        add_path_entry(self.root, self.machine())
        bash = shutil.which("bash")
        result = subprocess.run(
            [bash, "--noprofile", "--norc", "-c", f'PATH=/start; . "{self.home / ".zshrc"}"; printf %s "$PATH"'],
            capture_output=True, text=True, timeout=30, check=True,
        )
        self.assertEqual(result.stdout, "/start:" + str(bin_folder_of(self.root)))

    def test_a_line_of_the_user_that_names_the_folder_is_kept_as_theirs(self) -> None:
        file = self.home / ".zshrc"
        own = f"PATH=$PATH:{bin_folder_of(self.root)}\n"
        file.write_text(own)
        add_path_entry(self.root, self.machine())
        self.assertEqual(file.read_text(), own)
        self.assertEqual(self.record()[PATH_KEY]["kind"], NAMED_BY_USER_KIND)
        remove_path_entry(self.root, self.windows)
        self.assertEqual(file.read_text(), own)

    def test_an_edited_entry_is_named_with_the_lines_to_remove_by_hand(self) -> None:
        file = self.home / ".zshrc"
        add_path_entry(self.root, self.machine())
        file.write_text(file.read_text().replace("$PATH:", "$PATH:/else:"))
        lines = remove_path_entry(self.root, self.windows)
        self.assertEqual(len(lines), 1)
        self.assertIn(str(file), lines[0])
        self.assertNotIn(PATH_KEY, self.record())

    def test_linux_picks_the_startup_file_of_its_shell(self) -> None:
        add_path_entry(self.root, self.machine(LINUX, "/bin/bash"))
        self.assertTrue((self.home / ".bashrc").is_file())
        self.assertFalse((self.home / ".zshrc").exists())
        remove_path_entry(self.root, self.windows)
        add_path_entry(self.root, self.machine(LINUX, "/usr/bin/zsh"))
        self.assertTrue((self.home / ".zshrc").is_file())

    def test_an_unreadable_record_changes_nothing(self) -> None:
        record_file = self.root / LOCAL_FOLDER_NAME / RECORD_FILE_NAME
        record_file.parent.mkdir()
        record_file.write_text("{ not json")
        lines = add_path_entry(self.root, self.machine())
        self.assertEqual(len(lines), 1)
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertEqual(record_file.read_text(), "{ not json")

    def test_a_startup_file_that_cannot_be_read_is_a_line_with_nothing_recorded(self) -> None:
        (self.home / ".zshrc").mkdir()
        lines = add_path_entry(self.root, self.machine())
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.record(), {})

    def test_a_block_that_cannot_be_taken_off_stays_in_the_record_with_a_line(self) -> None:
        file = self.home / ".zshrc"
        add_path_entry(self.root, self.machine())
        file.chmod(0)
        self.addCleanup(file.chmod, 0o600)
        lines = remove_path_entry(self.root, self.windows)
        self.assertEqual(len(lines), 1)
        self.assertIn(PATH_KEY, self.record())


class TestPathEntryOnWindows(LaunchingTestCase):
    """The entry on the user's Path on Windows, through a fake shell."""

    def test_the_folder_is_appended_with_the_kind_kept(self) -> None:
        self.windows = FakeWindowsShell("String", r"%USERPROFILE%\tools;")
        add_path_entry(self.root, self.machine(WINDOWS))
        entry = windows_path.windows_form(str(bin_folder_of(self.root)))
        self.assertEqual((self.windows.kind, self.windows.value), ("String", r"%USERPROFILE%\tools;" + entry))
        self.assertEqual(self.record()[PATH_KEY], {"kind": USER_PATH_KIND, "entry": entry})
        self.assertFalse((self.home / ".zshrc").exists())

    def test_removal_keeps_the_other_entries_and_deletes_a_value_left_empty(self) -> None:
        self.windows = FakeWindowsShell("ExpandString", r"C:\tools")
        add_path_entry(self.root, self.machine(WINDOWS))
        remove_path_entry(self.root, self.windows)
        self.assertEqual((self.windows.kind, self.windows.value), ("ExpandString", r"C:\tools"))
        self.windows.kind, self.windows.value = None, ""
        add_path_entry(self.root, self.machine(WINDOWS))
        remove_path_entry(self.root, self.windows)
        self.assertIsNone(self.windows.kind)

    def test_a_folder_already_named_is_kept_as_the_users(self) -> None:
        folder = windows_path.windows_form(str(bin_folder_of(self.root)))
        self.windows = FakeWindowsShell("String", folder.upper() + "\\")
        add_path_entry(self.root, self.machine(WINDOWS))
        self.assertEqual(self.record()[PATH_KEY]["kind"], NAMED_BY_USER_KIND)
        self.assertEqual(self.windows.value, folder.upper() + "\\")

    def test_a_shell_that_fails_is_a_line_and_the_record_keeps_what_it_held(self) -> None:
        def failing(script: str) -> str:
            raise subprocess.CalledProcessError(1, "shell")

        self.windows = failing
        self.assertEqual(len(add_path_entry(self.root, self.machine(WINDOWS))), 1)
        self.assertEqual(self.record(), {})
        self.windows = FakeWindowsShell("String", r"C:\tools")
        add_path_entry(self.root, self.machine(WINDOWS))
        self.assertEqual(len(remove_path_entry(self.root, failing)), 1)
        self.assertIn(PATH_KEY, self.record())

    def test_a_value_of_another_kind_is_refused_with_a_line(self) -> None:
        self.windows = FakeWindowsShell("Binary", "")
        lines = add_path_entry(self.root, self.machine(WINDOWS))
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.record(), {})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
