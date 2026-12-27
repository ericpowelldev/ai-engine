"""Tests of the script `summary-instructions`: what it prints, how long that is, and its exit code when it cannot print."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
# The most characters of the printed text that an agent takes before it cuts it.
OUTPUT_LIMIT = 10_000

# VARIABLES ---------------------------------------------------------------- #

SCRIPT = import_module_file(MODULE_FOLDER / "features" / "compaction" / "scripts" / "summary_instructions.py")

# CORE - TESTS ---------------------------------------------------------------- #


class SummaryInstructionsTest(unittest.TestCase):
    def test_the_script_prints_the_instructions_within_the_output_limit_and_exits_zero(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = SCRIPT.main()
        self.assertEqual((code, output.getvalue()), (0, f"{SCRIPT.SUMMARY_INSTRUCTIONS}\n"))
        self.assertLess(len(output.getvalue()), OUTPUT_LIMIT)

    def test_an_output_that_cannot_be_written_still_exits_zero(self) -> None:
        closed = io.StringIO()
        closed.close()
        with contextlib.redirect_stdout(closed):
            self.assertEqual(SCRIPT.main(), 0)


if __name__ == "__main__":
    unittest.main()
