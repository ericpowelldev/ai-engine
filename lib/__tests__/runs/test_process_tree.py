"""Tests of stopping a process with every process that it started."""

# IMPORTS ---------------------------------------------------------------- #

import subprocess
import sys
import time
import unittest

from lib.runs.process_tree import run_within, stop_process_tree

# CONSTANTS ---------------------------------------------------------------- #

WAIT_SECONDS = 15
CHILD = "import time; print('up', flush=True); time.sleep(60)"
PARENT = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {CHILD!r}])"

# CORE - TESTS ---------------------------------------------------------------- #


class StopProcessTreeTest(unittest.TestCase):
    def test_a_process_ends_with_the_one_it_started(self) -> None:
        process = subprocess.Popen([sys.executable, "-c", PARENT], stdout=subprocess.PIPE, start_new_session=True)
        self.addCleanup(process.kill)
        self.assertEqual(process.stdout.readline().strip(), b"up")
        stop_process_tree(process)
        # The output closes only once the started process, which shares it, has ended too.
        self.assertEqual(process.communicate(timeout=WAIT_SECONDS)[0], b"")


class RunWithinTest(unittest.TestCase):
    def test_a_run_gives_its_output_and_exit_code_for_what_it_is_given(self) -> None:
        done = run_within([sys.executable, "-c", "import sys; print(sys.stdin.read()); sys.exit(3)"], WAIT_SECONDS, given="seed", encoding="utf-8")
        self.assertEqual((done.returncode, done.stdout.strip(), done.stderr), (3, "seed", ""))

    def test_the_time_limit_holds_when_a_started_process_keeps_the_output_open(self) -> None:
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            run_within([sys.executable, "-c", PARENT], 1)
        self.assertLess(time.monotonic() - started, WAIT_SECONDS)


if __name__ == "__main__":
    unittest.main()
