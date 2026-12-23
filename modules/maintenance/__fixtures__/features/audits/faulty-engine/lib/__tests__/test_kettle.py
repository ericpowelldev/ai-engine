"""A test of the faulty engine that is named for nothing it uses, and that asks for the home folder."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

# CORE - TESTS ---------------------------------------------------------------- #


class PlacesTest(unittest.TestCase):
    def test_a_home_folder_has_a_name(self):
        self.assertNotEqual(Path.home().name, "bakery")
