"""Tests of the transcript reader form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lib.__tests__.forms.handed_values import Handed
from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader, transcript_reader_for, transcript_reader_problem

# CONSTANTS ---------------------------------------------------------------- #

ABSOLUTE_READER = str(Path(tempfile.gettempdir()).resolve() / "reader.py")

# CORE - TRANSCRIPT READER TESTS ---------------------------------------------------------------- #


class TranscriptReaderTest(unittest.TestCase):
    def test_the_path_must_be_absolute(self) -> None:
        self.assertIsNone(transcript_reader_problem(build_transcript_reader("zed", ABSOLUTE_READER)))
        self.assertIsNotNone(transcript_reader_problem(build_transcript_reader("zed", "reader.py")))
        self.assertIsNotNone(transcript_reader_problem({"path": ABSOLUTE_READER}))

    def test_the_last_reader_handed_for_the_brand_wins(self) -> None:
        later = build_transcript_reader("zed", ABSOLUTE_READER + "x")
        handoffs = Handed({TRANSCRIPT_READER: [build_transcript_reader("zed", ABSOLUTE_READER), build_transcript_reader("other", ABSOLUTE_READER), later]})
        self.assertEqual(transcript_reader_for(handoffs, "zed"), (later, None))
        value, problem = transcript_reader_for(handoffs, "missing")
        self.assertIsNone(value)
        self.assertIn("missing", problem)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
