"""Tests of the connectors of the feature `wrap`: the piece of the always-on text that names the profile's folder for temporary files."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.features.modules.module_code import import_module_file
from lib.forms.always_on_text import ALWAYS_ON_TEXT

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SHARED_FOLDER = MODULE_FOLDER / "features" / "wrap" / "wiring" / "shared"
CONNECTORS = import_module_file(SHARED_FOLDER / "connectors.py")
TEMPORARY_FILES = import_module_file(SHARED_FOLDER / "temporary_files.py")

# CORE - TEMPORARY FILES TEXT ---------------------------------------------------------------- #


class TemporaryFilesTextTest(unittest.TestCase):
    def test_the_hand_connectors_hand_one_piece_that_names_the_profiles_temporary_folder(self) -> None:
        handed = []
        context = SimpleNamespace(places=SimpleNamespace(profile_folder="/srv/bakery-profile"), handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        for connector in CONNECTORS.HAND:
            connector(context)
        self.assertEqual([name for name, _value in handed], [ALWAYS_ON_TEXT])
        folder = TEMPORARY_FILES.temporary_folder(context.places.profile_folder)
        self.assertTrue(folder.is_relative_to(context.places.profile_folder))
        self.assertIn(folder.as_posix(), str(handed[0][1]))


if __name__ == "__main__":
    unittest.main()
