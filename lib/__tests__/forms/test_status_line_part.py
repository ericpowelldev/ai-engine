"""Tests of the status line part form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.status_line_part import build_status_line_part, status_line_part_problem

# CORE - STATUS LINE PART TESTS ---------------------------------------------------------------- #


class StatusLinePartTest(unittest.TestCase):
    def test_parts_with_missing_texts_are_refused(self) -> None:
        self.assertIsNone(status_line_part_problem(build_status_line_part("usage", "echo 1")))
        self.assertIsNotNone(status_line_part_problem({"name": "usage"}))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
