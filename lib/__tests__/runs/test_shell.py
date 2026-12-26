"""Tests of a command that runs through a POSIX shell: its quotes and its input, and a run over its limit."""

# IMPORTS ---------------------------------------------------------------- #

import subprocess
import unittest

from lib.runs.shell import find_bash, run_shell_within

# CONSTANTS ---------------------------------------------------------------- #

TIMEOUT_SECONDS = 20

# CORE - TESTS ---------------------------------------------------------------- #


@unittest.skipIf(find_bash() is None, "no bash was found")
class RunShellTest(unittest.TestCase):
    def test_the_shell_reads_single_quotes_and_the_command_reads_its_input(self) -> None:
        done = run_shell_within("printf '%s|' 'two words' \"$(cat)\"; exit 3", TIMEOUT_SECONDS, given="seed", encoding="utf-8")
        self.assertEqual((done.returncode, done.stdout), (3, "two words|seed|"))

    def test_a_command_over_its_limit_is_stopped(self) -> None:
        with self.assertRaises(subprocess.TimeoutExpired):
            run_shell_within("sleep 30", 0.5)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
