"""Tests of the figures read from the status line input: the window that the context counts toward, and an input without figures."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

LIMITS_FOLDER = Path(__file__).resolve().parents[5] / "features" / "limits"

UsageFigures = import_module_file(LIMITS_FOLDER / "limits_line.py").UsageFigures
figures_of = import_module_file(LIMITS_FOLDER / "wiring" / "claude" / "figures.py").figures_of

# CORE - TESTS ---------------------------------------------------------------- #


class FiguresTest(unittest.TestCase):
    def test_the_context_counts_toward_the_compact_window_when_one_is_set_else_the_models(self) -> None:
        data = {"context_window": {"context_window_size": 200000, "current_usage": {"input_tokens": 1, "cache_read_input_tokens": 2}}}
        self.assertEqual((figures_of(data, {}).context_limit, figures_of(data, {}).context_tokens), (200000, 3))
        self.assertEqual(figures_of(data, {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "100000"}).context_limit, 100000)
        self.assertEqual(figures_of({}, {}), UsageFigures())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
