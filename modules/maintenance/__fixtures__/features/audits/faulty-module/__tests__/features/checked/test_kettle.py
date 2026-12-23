"""A fixture test that is named for nothing it uses, and that asks for the home folder."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

# CORE - TESTS ---------------------------------------------------------------- #


class TidyTest(unittest.TestCase):
    def test_the_home_folder_is_not_the_script(self) -> None:
        self.assertNotEqual(Path.home().name, "tidy.py")


if __name__ == "__main__":
    unittest.main()
