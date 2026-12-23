"""Tests of the audit `outside_places`: code that reaches the home folder, names a shell startup file, or writes to a fixed place is a candidate that says what it reaches, and a docstring, a text that is only shown to a person, a path that the code is given, and a project's profile are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

outside_places = import_module_file(RULES_FOLDER / "outside_places.py")

# CONSTANTS ---------------------------------------------------------------- #

# The planted texts are put together here so that no line of this file holds one whole.
HOME_CALL = "Path." + "home()"
EXPAND = "expand" + "user"
HOME_VARIABLE = "HO" + "ME"
WINDOWS_VARIABLE = "USER" + "PROFILE"
STARTUP_FILE = "." + "zsh" + "rc"
PROFILE = "." + "profile"

# CORE - TESTS ---------------------------------------------------------------- #


class OutsidePlacesTest(unittest.TestCase):
    def messages(self, code: str, name: str = "code.py") -> List[str]:
        """Give the messages about one code file."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / name).write_text(code, encoding="utf-8")
            return [finding.message for finding in outside_places.outside_place_findings([folder / name, folder / "missing.py"], folder)]

    def test_each_way_to_the_home_folder_and_a_startup_file_is_found_and_named(self) -> None:
        for code, named in (
            (f"base = {HOME_CALL}", "Path.home()"),
            (f'base = os.path.{EXPAND}("~")', "expands ~ to"),
            (f'base = Path("~/notes").{EXPAND}()', "~/notes"),
            (f'base = os.environ["{HOME_VARIABLE}"]', f"the variable {HOME_VARIABLE}"),
            (f'base = environ.get("{WINDOWS_VARIABLE}")', f"the variable {WINDOWS_VARIABLE}"),
            (f'NAME = "{HOME_VARIABLE}"', f"the variable {HOME_VARIABLE}"),
            (f'rc = folder / "{STARTUP_FILE}"', STARTUP_FILE),
            (f'rc = "~/{PROFILE}"', f"~/{PROFILE}"),
            (f'rc = home / "{PROFILE}"', f"~/{PROFILE}"),
            (f'rc = os.path.join(self.home_folder, "{PROFILE}")', f"~/{PROFILE}"),
            (f'rc = "%s/{PROFILE}" % home', f"~/{PROFILE}"),
            (f'rc = folder / ("." + "{STARTUP_FILE[1:]}")', STARTUP_FILE),
            (f'NAMES = {{"shell": "{STARTUP_FILE[1:]}"}}', STARTUP_FILE[1:]),
            ('rc = folder / f".{shell}rc"', ".{}rc"),
            ('rc = folder / ("." + shell + "rc")', ".{}rc"),
            ('rc = folder / ".{}rc".format(shell)', ".{}rc"),
            (f'subprocess.run(["sh", "-c", "echo x >> {STARTUP_FILE}"])', STARTUP_FILE),
            (f'print(line, file=open(folder / "{STARTUP_FILE}", "a"))', STARTUP_FILE),
        ):
            with self.subTest(code=code):
                messages = self.messages(code + "\n")
                self.assertEqual(len(messages), 1)
                self.assertIn(named, messages[0])
                self.assertIn(code, messages[0])

    def test_a_startup_file_that_a_text_only_names_to_a_person_is_not_found(self) -> None:
        for code in (
            f'print("{STARTUP_FILE}")',
            f'sys.stderr.write("{STARTUP_FILE}")',
            f'raise ValueError("{STARTUP_FILE}")',
            f'INTRO = "Add this line to {STARTUP_FILE}, then open a new shell."',
            f'FILE = "{STARTUP_FILE}"\ntext = f"The line goes into {{FILE}}."\nprint(text)',
            'name = f".{shell}.json"',
            'name = f"{shell}rc"',
        ):
            with self.subTest(code=code):
                self.assertEqual(self.messages(code + "\n"), [])

    def test_a_write_to_a_fixed_place_is_found_through_the_names_that_stand_for_it(self) -> None:
        for code, place in (
            ('Path("/etc/tool.json").write_text(text)', "/etc/tool.json"),
            ('open("/var/tool.log", "a")', "/var/tool.log"),
            ('shutil.copy(source, os.path.join("/usr/local", name))', "/usr/local"),
            ('target = Path("/opt") / name\ntarget.mkdir()', "/opt"),
            ('Path(f"/srv/{name}").open("w")', "/srv/"),
        ):
            with self.subTest(code=code):
                messages = self.messages(code + "\n")
                self.assertEqual(len(messages), 1)
                self.assertIn(f"writes to {place}, ", messages[0])

    def test_what_the_code_is_given_and_what_only_reads_or_describes_is_not_found(self) -> None:
        for code in (
            f'"""Reads {HOME_CALL} and {STARTUP_FILE}."""',
            f"# {HOME_CALL}",
            f"folder = Path(given).{EXPAND}()",
            f'folder = root / "{PROFILE}"',
            f'folder = "{PROFILE}/"',
            f'environment.update({HOME_VARIABLE}=str(folder))',
            f'NAMES = frozenset({{"{HOME_VARIABLE}", "PATH"}})',
            'text = Path("/etc/hosts").read_text()',
            'open("/etc/hosts")',
            '(folder / "notes.md").write_text(text)',
            'name = path.replace("/private", "")',
        ):
            with self.subTest(code=code):
                self.assertEqual(self.messages(code + "\n"), [])

    def test_a_shell_script_is_read_by_its_lines_and_its_comments_are_left_out(self) -> None:
        script = "\n".join(["#!/bin/sh", f"# reads ${HOME_VARIABLE}", f'cd "${HOME_VARIABLE}/x"', "echo x > /etc/tool.conf", "echo x > /dev/null 2>&1", f"echo 'add it to ~/{STARTUP_FILE}' >&2", f"cat ~/{STARTUP_FILE}"])
        messages = self.messages(script + "\n", "run.sh")
        self.assertEqual([part for message in messages for part in ("home folder", "/etc/tool.conf,", "startup file") if part in message], ["home folder", "/etc/tool.conf,", "home folder", "startup file"])

    def test_the_home_mark_of_a_shell_line_is_told_from_the_match_operator_of_awk(self) -> None:
        for line in ("cd ~", "cd ~/", "ls ~/x", "(cd ~)", 'ls "~/x"', 'cd "~"', "cd ~ && ls"):
            with self.subTest(line=line):
                self.assertEqual(len(self.messages(line + "\n", "run.sh")), 1)
        for line in ("awk '$1 ~ /^-x/' list", "awk 'word !~ /x/' list", "awk '$1 ~ \"x\"' list", "awk '$2 !~ pattern' list", "awk '/^~/' list", "awk '/^(```|~~~)/' list"):
            with self.subTest(line=line):
                self.assertEqual(self.messages(line + "\n", "run.sh"), [])

    def test_the_end_of_a_tag_is_no_redirect(self) -> None:
        self.assertEqual(self.messages("<string>/bin/bash</string>\n", "run.sh"), [])
        self.assertEqual(len(self.messages('echo "<b>x</b>" >/etc/tool.conf\n', "run.sh")), 1)
        self.assertEqual(len(self.messages("sort <list >/etc/tool.conf\n", "run.sh")), 1)


if __name__ == "__main__":
    unittest.main()
