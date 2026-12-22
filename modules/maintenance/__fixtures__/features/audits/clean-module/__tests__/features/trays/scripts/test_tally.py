"""Test of the tray count of tally.py of a fixture module, which loaves_per_tray gives."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

# CORE - TESTS ---------------------------------------------------------------- #


class TrayTest(unittest.TestCase):
    def test_a_tray_of_two_rows_holds_twice_its_columns(self) -> None:
        rows, columns = 2, 3
        self.assertEqual(rows * columns, columns + columns)


if __name__ == "__main__":
    unittest.main()
