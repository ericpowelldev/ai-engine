"""Tests of the kept verdicts when several runs write them at once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from baseline.features.modules.module_code import import_module_file

AUDITS_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits"

verdict_store = import_module_file(AUDITS_FOLDER / "verdict_store.py")

# CONSTANTS ---------------------------------------------------------------- #

ITEM = {"id": "jars:stated", "question": "Is it stated?", "evidence": "The line"}
RUNS = 6

# CORE - TESTS ---------------------------------------------------------------- #


class VerdictStoreTest(unittest.TestCase):
    def test_runs_that_keep_their_verdicts_at_once_lose_none(self) -> None:
        judged = [verdict_store.new_verdict({"hash": str(number), "path": "jars.py"}, "writes", ITEM, "reader", []) for number in range(RUNS)]
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "verdicts" / "jars.json"
            start = Barrier(RUNS)

            def keep(verdict: dict) -> None:
                """Keep the verdict of one run once every run is ready to."""
                start.wait()
                verdict_store.keep_in_file(file, verdict, [], None)

            with ThreadPoolExecutor(RUNS) as pool:
                list(pool.map(keep, judged))
            self.assertEqual(verdict_store.read_store(file).verdicts, {key: value for verdict in judged for key, value in verdict.items()})
            self.assertEqual(list(file.parent.iterdir()), [file])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
