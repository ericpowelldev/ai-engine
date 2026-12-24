"""Tests of what the change to the machine leaves to do: a line of a startup file that sets the desktop app's variable again, and not a value on Windows that the change replaces."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import unittest
from typing import Dict
from unittest import mock

from baseline.__tests__.features.entry.scripts.temporary_engine_case import TemporaryEngineTestCase
from baseline.features.launching import machine_changes
from baseline.features.launching.machine import MAC, WINDOWS, Machine
from baseline.features.launching.windows_user_values import REG_SZ, Value
from baseline.features.setup.change_step import change_machine
from baseline.features.setup.questions import Questions
from baseline.features.setup.setup_run import SetupRun

# CONSTANTS ---------------------------------------------------------------- #

VARIABLE = "BRANDX_APP_HOME"

# CORE - CHANGE STEP TESTS ---------------------------------------------------------------- #


class ChangeStepTest(TemporaryEngineTestCase):
    def change(self, platform: str) -> SetupRun:
        """Make the accepted change for a desktop app on a platform, and keep the output."""
        environ = {"HOME": str(self.home), "PATH": str(self.programs), "SHELL": "/bin/zsh"}
        run = SetupRun(str(self.base / "work"), self.engine, Machine(platform, self.home), environ, Questions(False))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            change_machine(run, [(VARIABLE, "/wired")], None, True)
        self.output = output.getvalue()
        return run

    def test_a_value_that_is_replaced_on_windows_is_shown_and_not_left_to_do(self) -> None:
        values: Dict[str, Value] = {VARIABLE: ("/other", REG_SZ)}
        with mock.patch.object(machine_changes, "UserValues", lambda: mock.Mock(read=values.get, write=values.update)):
            run = self.change(WINDOWS)
        self.assertEqual(values[VARIABLE], ("/wired", REG_SZ))
        self.assertIn(f"Note: {VARIABLE}", self.output)
        self.assertEqual(run.left_to_do, [])

    def test_a_line_of_a_startup_file_that_sets_the_variable_again_is_left_to_do(self) -> None:
        (self.home / ".zshrc").write_text(f"export {VARIABLE}=/other\n", encoding="utf-8")
        run = self.change(MAC)
        self.assertEqual(len(run.left_to_do), 1)
        self.assertIn(VARIABLE, run.left_to_do[0])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
