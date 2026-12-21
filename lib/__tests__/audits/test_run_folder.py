"""Tests of the run folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lib.audits.run_folder import make_run_folder

# CORE - RUN FOLDER ---------------------------------------------------------------- #


class RunFolderTest(unittest.TestCase):
    def test_each_run_gets_a_new_empty_folder_inside_the_base(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / "runs"
            first, second = make_run_folder(base), make_run_folder(base)
            self.assertNotEqual(first, second)
            for made in (first, second):
                self.assertEqual(made.parent, base)
                self.assertEqual(list(made.iterdir()), [])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
