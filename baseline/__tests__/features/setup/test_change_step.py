"""Tests of the step that changes the machine: what it leaves to do, which is a line of a startup file that sets the desktop app's variable again and not a value on Windows that the change replaces, and when the profile scripts of PowerShell lose a function."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import unittest
from typing import Dict, List, Sequence
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_program
from baseline.__tests__.features.entry.scripts.temporary_engine_case import TemporaryEngineTestCase
from baseline.features.launching import machine_changes
from baseline.features.launching.machine import MAC, WINDOWS, Machine
from baseline.features.launching.plain_commands import PlainCommand, powershell_alias
from baseline.features.launching.powershell_profiles import POWERSHELL_PROGRAMS, REFUSING_POLICIES
from baseline.features.launching.windows_user_values import REG_SZ, Value
from baseline.features.setup.change_step import change_machine
from baseline.features.setup.questions import Questions
from baseline.features.setup.setup_run import SetupRun

# CONSTANTS ---------------------------------------------------------------- #

VARIABLE = "BRANDX_APP_HOME"
COMMAND = PlainCommand("brandx", "brandx-bakery")

# CORE - CHANGE STEP TESTS ---------------------------------------------------------------- #


class ChangeStepTest(TemporaryEngineTestCase):
    def change(self, platform: str, commands: Sequence[PlainCommand] = ()) -> SetupRun:
        """Make the accepted change for a desktop app, and for some commands, on a platform, and keep the output."""
        environ = {"HOME": str(self.home), "PATH": str(self.programs), "SHELL": "/bin/zsh"}
        run = SetupRun(str(self.base / "work"), self.engine, Machine(platform, self.home), environ, Questions(False))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            change_machine(run, [(VARIABLE, "/wired")], commands, None, True)
        self.output = output.getvalue()
        return run

    def test_a_value_that_is_replaced_on_windows_is_shown_and_not_left_to_do(self) -> None:
        values: Dict[str, Value] = {VARIABLE: ("/other", REG_SZ)}
        with mock.patch.object(machine_changes, "UserValues", lambda: mock.Mock(read=values.get, write=values.update)):
            run = self.change(WINDOWS)
        self.assertEqual(values[VARIABLE], ("/wired", REG_SZ))
        self.assertIn(f"Note: {VARIABLE}", self.output)
        self.assertEqual(run.left_to_do, [])

    @unittest.skipIf(os.name == "nt", "the stand-in is a shell script")
    def test_a_powershell_keeps_its_function_while_one_does_not_answer(self) -> None:
        failing, other = POWERSHELL_PROGRAMS
        scripts = [self.home / f"{program}.ps1" for program in POWERSHELL_PROGRAMS]

        def stand_in(program: str, text: str) -> None:
            """Put a stand-in PowerShell on the path."""
            write_program(self.programs / program, f"#!/bin/sh\n{text}\n")

        def answering(script: int, policy: str = "RemoteSigned") -> str:
            """Give the text of a stand-in that names a profile script and a policy."""
            return f"echo '{scripts[script]}'; echo {policy}"

        def have_function() -> List[bool]:
            """Tell of each profile script whether it holds the function."""
            return [script.exists() and powershell_alias(COMMAND) in script.read_text(encoding="utf-8") for script in scripts]

        values: Dict[str, Value] = {}
        with mock.patch.object(machine_changes, "UserValues", lambda: mock.Mock(read=values.get, write=values.update)):
            stand_in(failing, answering(0))
            stand_in(other, answering(1))
            self.change(WINDOWS, [COMMAND])
            self.assertEqual(have_function(), [True, True])

            # A Failed Query //

            stand_in(failing, "exit 1")
            run = self.change(WINDOWS, [COMMAND])
            self.assertEqual(have_function(), [True, True])
            self.assertEqual(len(run.left_to_do), 1)
            for text in (failing, "run setup again"):
                self.assertIn(text, run.left_to_do[0])

            # A Refusing Policy //

            stand_in(failing, answering(0))
            stand_in(other, answering(1, REFUSING_POLICIES[0]))
            run = self.change(WINDOWS, [COMMAND])
            self.assertEqual((have_function(), run.left_to_do), ([True, False], []))
            self.assertIn(f"execution policy of {other}", self.output)

            # A Dropped Default //

            stand_in(other, answering(1))
            self.change(WINDOWS, [COMMAND])
            stand_in(failing, "exit 1")
            run = self.change(WINDOWS)
            self.assertEqual((have_function(), run.left_to_do), ([False, False], []))

    def test_a_line_of_a_startup_file_that_sets_the_variable_again_is_left_to_do(self) -> None:
        (self.home / ".zshrc").write_text(f"export {VARIABLE}=/other\n", encoding="utf-8")
        run = self.change(MAC)
        self.assertEqual(len(run.left_to_do), 1)
        self.assertIn(VARIABLE, run.left_to_do[0])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
