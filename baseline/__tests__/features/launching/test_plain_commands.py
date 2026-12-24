"""Tests of the functions and the alias of the agents' own commands, the functions run in each shell that this machine has."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseline.features.launching.plain_commands import PlainCommand, can_be_function, powershell_alias, shell_function
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

COMMAND = PlainCommand("brandx", "brandx-bakery")
SHELLS = [found for found in (shutil.which("bash"), shutil.which("zsh")) if found]

# CORE - PLAIN COMMAND TESTS ---------------------------------------------------------------- #


@unittest.skipIf(os.name == "nt" or not SHELLS, "no shell that reads the function")
class ShellFunctionTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.bin = Path(folder.name)
        for name in (COMMAND.program, COMMAND.launcher):
            self.put(name)

    def put(self, name: str) -> None:
        """Write a program that prints its name, its arguments, and its input."""
        file = self.bin / name
        file.write_text(f'#!/bin/sh\nprintf "%s|" {name} "$@"\ncat\n', encoding="utf-8")
        file.chmod(0o755)

    def run_in(self, shell: str, **environ: str) -> str:
        """Define the function under an alias of the same name in a strict shell, then start the command with an argument that has a space."""
        script = f"alias {COMMAND.program}=other\n{shell_function(COMMAND)}\nunalias {COMMAND.program}\nset -u\n{COMMAND.program} 'a b' -- c"
        options = ["-f"] if shell.endswith("zsh") else ["--norc", "--noprofile"]
        return subprocess.run([shell, *options, "-c", script], env={"PATH": f"{self.bin}:/usr/bin:/bin", **environ}, input="piped", capture_output=True, text=True, timeout=20).stdout

    def test_the_launcher_starts_except_in_a_session_or_when_it_is_gone(self) -> None:
        passed_on = "|a b|--|c|piped"
        for shell in SHELLS:
            with self.subTest(shell=shell):
                self.assertEqual(self.run_in(shell), COMMAND.launcher + passed_on)
                self.assertEqual(self.run_in(shell, **{WIRED_FOLDER_VARIABLE: "/wired"}), COMMAND.program + passed_on)
                (self.bin / COMMAND.launcher).unlink()
                self.assertEqual(self.run_in(shell), COMMAND.program + passed_on)
                self.put(COMMAND.launcher)


class FunctionFormTest(unittest.TestCase):
    def test_a_path_names_no_function(self) -> None:
        self.assertEqual([can_be_function(name) for name in ("brandx", "brand-x", "/bin/brandx", "brandx.exe", "")], [True, True, False, False, False])

    def test_the_powershell_alias_is_one_line_that_names_both_and_closes_what_it_opens(self) -> None:
        line = powershell_alias(COMMAND)
        self.assertNotIn("\n", line)
        self.assertEqual(line.count("{"), line.count("}"))
        for name in (COMMAND.program, COMMAND.launcher, WIRED_FOLDER_VARIABLE):
            self.assertIn(name, line)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
