"""Tests of the run folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

run_folder = import_module_file(RULES_FOLDER / "run_folder.py")

# CORE - RUN FOLDER ---------------------------------------------------------------- #


class RunFolderTest(unittest.TestCase):
    def test_each_run_gets_a_new_empty_folder_inside_the_base(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / "runs"
            first, second = run_folder.make_run_folder(base), run_folder.make_run_folder(base)
            self.assertNotEqual(first, second)
            for made in (first, second):
                self.assertEqual(made.parent, base)
                self.assertEqual(list(made.iterdir()), [])

    def test_only_the_older_finished_runs_of_the_same_kind_are_removed(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve()

            def finished(kind: str, at: int) -> Path:
                """Make a finished run whose report was written at a time."""
                made = run_folder.make_run_folder(base, kind)
                for name in (run_folder.INVENTORY_FILE, run_folder.REPORT_FILE):
                    (made / name).write_text("x", encoding="utf-8")
                os.utime(made / run_folder.REPORT_FILE, (at, at))
                return made

            oldest, older, old = (finished("oven", at) for at in (1, 2, 3))
            others = [finished("oven-rack", 1), run_folder.make_run_folder(base, "oven"), base / "verdicts"]
            others[-1].mkdir()
            own = finished("oven", 4)
            self.assertEqual(run_folder.remove_older_runs(own, 2), [])
            self.assertEqual(set(base.iterdir()), {own, old, *others})
            self.assertFalse(oldest.exists() or older.exists())

    def test_nothing_is_removed_beside_a_folder_that_is_not_named_as_a_run(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            places = [Path(folder) / name for name in ("oven-1", "oven-2")]
            for place in places:
                place.mkdir()
                for name in (run_folder.INVENTORY_FILE, run_folder.REPORT_FILE):
                    (place / name).write_text("x", encoding="utf-8")
            self.assertEqual(run_folder.remove_older_runs(places[0], 1), [])
            self.assertTrue(places[1].is_dir())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
