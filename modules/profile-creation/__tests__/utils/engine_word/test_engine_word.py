"""Tests of the script `engine-word` of profile-creation: each word it allows is a script of the engine's entry script, and any other word is refused."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path

from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[3] / "utils" / "engine_word" / "engine_word.py"

# VARIABLES ---------------------------------------------------------------- #

ENGINE_WORD = load_python_file(SCRIPT, "profile_creation_engine_word", once=True)

# CORE - TESTS ---------------------------------------------------------------- #


class EngineWordTest(unittest.TestCase):
    def test_each_allowed_word_names_a_script_of_the_engine(self) -> None:
        for word in ENGINE_WORD.ALLOWED_WORDS:
            self.assertIsNotNone(importlib.util.find_spec(f"baseline.scripts.{word.replace('-', '_')}"), word)

    def test_a_word_outside_the_allowed_ones_is_refused(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(USAGE_EXIT_CODE, ENGINE_WORD.main(["launch"]))


if __name__ == "__main__":
    unittest.main()
