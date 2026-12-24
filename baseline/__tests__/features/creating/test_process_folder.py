"""Tests of the ignore file of a process folder: what it gets, and what stays."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.creating.process_folder import IGNORE_FILE_NAME, create_process_folder, with_missing_patterns
from baseline.file_names import ENGINE_ROOT, LOCAL_FOLDER_NAME

# CORE - IGNORE FILE TESTS ---------------------------------------------------------------- #


class IgnoreFileTest(unittest.TestCase):
    def test_only_missing_patterns_are_added_and_everything_else_stays(self) -> None:
        self.assertEqual(with_missing_patterns("# mine\n/.local\nnotes", "# theirs\n.local/\n/engine/\n"), "# mine\n/.local\nnotes\n/engine/\n")
        self.assertEqual(with_missing_patterns("engine", "/engine/\n"), "engine")

    def test_an_engine_outside_the_folder_gets_no_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            create_process_folder(Path(temporary), Path(ENGINE_ROOT))
            lines = (Path(temporary) / IGNORE_FILE_NAME).read_text(encoding="utf-8").splitlines()
        self.assertEqual([line for line in lines if line and not line.startswith("#")], [f"{LOCAL_FOLDER_NAME}/"])


if __name__ == "__main__":
    unittest.main()
