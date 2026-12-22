"""Tests of the script `engine-word`: each word it allows runs that script of the engine's entry script, and any other word is refused."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import pkgutil
import unittest
from pathlib import Path

from baseline.features.entry import scripts
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[4] / "features" / "engine_words" / "scripts" / "engine_word.py"

# VARIABLES ---------------------------------------------------------------- #

ENGINE_WORD = import_module_file(SCRIPT)

# CORE - TESTS ---------------------------------------------------------------- #


class EngineWordTest(unittest.TestCase):
    def test_each_allowed_word_runs_the_script_of_the_engine(self) -> None:
        for word in ENGINE_WORD.ALLOWED_WORDS:
            with self.subTest(word=word):
                output = io.StringIO()
                with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as exit_of_help:
                    ENGINE_WORD.main([word, "--help"])
                self.assertEqual(exit_of_help.exception.code, 0)
                self.assertIn(f"engine.py {word}", output.getvalue())

    def test_every_other_word_is_refused(self) -> None:
        others = [info.name.replace("_", "-") for info in pkgutil.iter_modules(scripts.__path__)]
        for word in [*(set(others) - set(ENGINE_WORD.ALLOWED_WORDS)), "no-such-word", ""]:
            with self.subTest(word=word), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ENGINE_WORD.main([word, "--help"]), USAGE_EXIT_CODE)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
