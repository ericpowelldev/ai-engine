"""Tests of prompt_line.py: the script that prints the line added to each prompt."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import tempfile
import unittest
from pathlib import Path


from baseline.features.modules.module_code import import_module_file
# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
CODE_FOLDER = MODULE_FOLDER / "features" / "on_demand"

prompt_line = import_module_file(CODE_FOLDER / "scripts" / "prompt_line.py")

# CORE - TESTS ---------------------------------------------------------------- #


class PromptLineTest(unittest.TestCase):
    def printed(self, argv) -> str:
        """Run the script with the given arguments, giving what it prints."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(prompt_line.main(argv), 0)
        return output.getvalue()

    def test_the_line_of_the_file_is_printed_and_a_missing_or_empty_file_prints_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            line = Path(temporary) / "line.txt"
            line.write_text("Load the piece first.\n", encoding="utf-8")
            self.assertEqual(self.printed([str(line)]), "Load the piece first.\n")
            line.write_text("", encoding="utf-8")
            self.assertEqual(self.printed([str(line)]), "")
            self.assertEqual(self.printed([str(Path(temporary) / "missing.txt")]), "")
            self.assertEqual(self.printed([]), "")


if __name__ == "__main__":
    unittest.main()
