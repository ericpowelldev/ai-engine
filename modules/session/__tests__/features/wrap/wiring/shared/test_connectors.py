"""Tests of the connectors of the feature `wrap`: the piece of the always-on text and the part for a worker, which name the profile's folder for temporary files."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.features.modules.module_code import import_module_file
from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.worker_part import WORKER_PART, worker_part_problem

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SHARED_FOLDER = MODULE_FOLDER / "features" / "wrap" / "wiring" / "shared"
CONNECTORS = import_module_file(SHARED_FOLDER / "connectors.py")
TEMPORARY_FILES = import_module_file(SHARED_FOLDER / "temporary_files.py")

# CORE - TEMPORARY FILES TEXT ---------------------------------------------------------------- #


class TemporaryFilesTextTest(unittest.TestCase):
    def test_the_hand_connectors_hand_the_session_and_its_workers_one_text_each_that_names_the_profiles_temporary_folder(self) -> None:
        handed = []
        context = SimpleNamespace(places=SimpleNamespace(profile_folder="/srv/bakery-profile"), handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        for connector in CONNECTORS.HAND:
            connector(context)
        self.assertEqual([name for name, _value in handed], [ALWAYS_ON_TEXT, WORKER_PART])
        folder = TEMPORARY_FILES.temporary_folder(context.places.profile_folder)
        self.assertTrue(folder.is_relative_to(context.places.profile_folder))
        main, worker = (value for _name, value in handed)
        self.assertIsNone(worker_part_problem(worker))
        self.assertEqual(worker["content_type"], TEMPORARY_FILES.WORKER_CONTENT_TYPE)
        for text, kept_file_line in ((main["text"], TEMPORARY_FILES.MAIN_KEPT_FILE_LINE), (worker["text"], TEMPORARY_FILES.WORKER_KEPT_FILE_LINE)):
            self.assertIn(folder.as_posix(), text)
            self.assertTrue(text.endswith(kept_file_line))
        self.assertEqual(main["text"].splitlines()[:-1], worker["text"].splitlines()[:-1])


if __name__ == "__main__":
    unittest.main()
