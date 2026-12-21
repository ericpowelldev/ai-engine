"""Tests of the script `get`: an unknown name prints nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "value_test_case.py", once=True)

GET_VALUE = kit.GET_VALUE

# CORE - TESTS ---------------------------------------------------------------- #


class GetValueTest(kit.ValueTestCase):
    def test_an_unknown_name_prints_nothing(self) -> None:
        self.assertEqual(self.run_script(GET_VALUE, ["missing"]), (0, "", ""))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
