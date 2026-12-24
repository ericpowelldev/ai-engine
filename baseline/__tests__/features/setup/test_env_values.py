"""Tests of the home folder in a value that setup is given."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.setup.env_values import with_home

# CONSTANTS ---------------------------------------------------------------- #

HOME = Path("/homes/baker")

# CORE - HOME TESTS ---------------------------------------------------------------- #


class WithHomeTest(unittest.TestCase):
    def test_a_mark_that_starts_the_value_becomes_the_home_folder(self) -> None:
        self.assertEqual(with_home("~", HOME), HOME.as_posix())
        self.assertEqual(with_home("~/recipes/rye", HOME), (HOME / "recipes" / "rye").as_posix())

    def test_a_mark_anywhere_else_stays(self) -> None:
        for value in ("", "/work/~old", "~baker/recipes", "D:/recipes~"):
            with self.subTest(value=value):
                self.assertEqual(with_home(value, HOME), value)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
