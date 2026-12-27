"""Tests of the origin of a session: what is written is read back, and a missing or damaged file gives nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# VARIABLES ---------------------------------------------------------------- #

ORIGIN = import_module_file(Path(__file__).resolve().parents[3] / "features" / "values" / "session_origin.py")

# CORE - TESTS ---------------------------------------------------------------- #


class SessionOriginTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_a_written_origin_is_read_back_and_a_later_one_takes_its_place(self) -> None:
        for origin in (ORIGIN.SessionOrigin("/srv/bakery", "/srv/logs/one.jsonl"), ORIGIN.SessionOrigin("/srv/café", "")):
            ORIGIN.write_origin(self.folder, origin)
            self.assertEqual(ORIGIN.read_origin(self.folder), origin)

    def test_a_missing_or_damaged_file_gives_nothing(self) -> None:
        self.assertIsNone(ORIGIN.read_origin(self.folder))
        for text in ("not json", "[1]", "{}", f'{{"{ORIGIN.FOLDER_KEY}": 3}}'):
            (self.folder / ORIGIN.ORIGIN_FILE_NAME).write_text(text, encoding="utf-8")
            with self.subTest(text=text):
                self.assertIsNone(ORIGIN.read_origin(self.folder))


if __name__ == "__main__":
    unittest.main()
