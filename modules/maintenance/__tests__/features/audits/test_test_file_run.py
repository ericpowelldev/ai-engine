"""Tests of running one test file alone within a time limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
ENGINE_ROOT = MODULE_FOLDER.parents[1]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "audits"
TIME_LIMIT_SECONDS = 3
GONE_WAIT_SECONDS = 5

run_test_file = import_module_file(MODULE_FOLDER / "features" / "audits" / "test_file_run.py").run_test_file

# HELPERS ---------------------------------------------------------------- #


def process_exists(pid: int) -> bool:
    """Tell whether a process with this id is still alive."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


# CORE - TEST FILE RUN TESTS ---------------------------------------------------------------- #


class RunTestFileTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)

    def test_a_passing_file_gives_none(self) -> None:
        self.assertIsNone(run_test_file(ENGINE_ROOT, FIXTURES / "test_passing.py", TIME_LIMIT_SECONDS * 10, self.home))

    def test_a_failing_file_gives_the_last_line_of_its_output(self) -> None:
        reason = run_test_file(ENGINE_ROOT, FIXTURES / "test_failing.py", TIME_LIMIT_SECONDS * 10, self.home)
        self.assertIsNotNone(reason)
        self.assertNotIn("\n", reason)
        self.assertIn("FAILED", reason)

    def test_a_file_over_its_limit_is_stopped_with_the_child_it_started(self) -> None:
        reason = run_test_file(ENGINE_ROOT, FIXTURES / "test_hanging.py", TIME_LIMIT_SECONDS, self.home)
        self.assertEqual(reason, f"ran over its time limit of {TIME_LIMIT_SECONDS} seconds")
        child = int((self.home / "child.pid").read_text(encoding="utf-8"))
        deadline = time.monotonic() + GONE_WAIT_SECONDS
        while process_exists(child) and time.monotonic() < deadline:
            time.sleep(0.1)
        self.assertFalse(process_exists(child))

    def test_a_failing_file_that_prints_bytes_that_are_no_text_gives_a_reason(self) -> None:
        printing = self.home / "test_bytes.py"
        printing.write_text('import os\nimport unittest\n\n\nclass BytesTest(unittest.TestCase):\n    def test_bytes(self):\n        os.write(1, b"\\xff\\n")\n        self.fail("no")\n', encoding="utf-8")
        self.assertIsNotNone(run_test_file(ENGINE_ROOT, printing, TIME_LIMIT_SECONDS * 10, self.home))

    def test_a_file_with_no_test_is_a_failure(self) -> None:
        empty = self.home / "test_empty.py"
        empty.write_text('"""Nothing."""\n', encoding="utf-8")
        self.assertEqual(run_test_file(ENGINE_ROOT, empty, TIME_LIMIT_SECONDS * 10, self.home), "ran no test")


if __name__ == "__main__":
    unittest.main()
