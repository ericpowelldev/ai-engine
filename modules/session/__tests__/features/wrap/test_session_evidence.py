"""Tests of session_evidence.py: the in-use time, with and without the wrap's settings, and the files that a session wrote."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.files.python_file import load_python_file
from lib.transcripts.model import Thread, WrittenFile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

kit = load_python_file(MODULE_FOLDER / "__tests__" / "content" / "skills" / "wrap" / "scripts" / "wrap_test_case.py", once=True)
evidence = import_module_file(MODULE_FOLDER / "features" / "wrap" / "session_evidence.py")
leftovers = import_module_file(MODULE_FOLDER / "features" / "wrap" / "leftovers.py")

# CORE - TESTS ---------------------------------------------------------------- #


class SessionEvidenceTest(kit.WrapTestCase):
    def test_the_in_use_time_comes_from_the_settings_and_without_them_everything_counts_as_in_use(self) -> None:
        now, hours = 1_000_000.0, 2
        session = evidence.WrappedSession(now)
        self.assertEqual(evidence.gather_evidence(session, self.environ, now).in_use_since, 0.0)
        self.write_settings(in_use_hours=hours, leftover_patterns=["oven-*"])
        found = evidence.gather_evidence(session, self.environ, now)
        self.assertEqual((found.in_use_since, found.leftover_patterns), (now - hours * evidence.SECONDS_PER_HOUR, ("oven-*",)))

    def test_a_written_file_is_given_once_as_it_was_spelled_and_only_when_the_session_itself_wrote_it(self) -> None:
        path = self.work / "Mixed Case.txt"
        items = [(path, 20.0), (path.parent / "." / path.name, 30.0), (self.work / "before.txt", 5.0), (Path("relative.txt"), 20.0)]
        threads = [Thread("main", written_files=[WrittenFile(str(name), "write", 1, moment) for name, moment in items])]
        self.assertEqual(evidence.written_paths(threads, leftovers.gather_traces(threads, kit.SESSION, 10.0)), [path.as_posix()])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
