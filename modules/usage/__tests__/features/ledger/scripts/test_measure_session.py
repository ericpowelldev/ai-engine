"""Tests of the measure of one session on a ledger collected from a fixture transcript: found by its file, by its identifier, or as the current session."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.values import SESSION_ID_VARIABLE
from lib.transcripts.readers import token_weights

kit = load_python_file(Path(__file__).resolve().parents[1] / "usage_test_case.py", once=True)

measure_session = kit.measure_session
ENTRY = kit.ENTRY
READER = kit.READER
TRANSCRIPT = kit.TRANSCRIPT
WORKER_TRANSCRIPT = kit.WORKER_TRANSCRIPT
run_main = kit.run_main
write_ledger = kit.write_ledger
write_wired_folder = kit.write_wired_folder

# CORE - TESTS ---------------------------------------------------------------- #


class MeasureSessionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls._temporary.name)
        ledger = cls.root / "ledger"
        write_ledger(ledger)
        cls.wired = write_wired_folder(cls.root, ledger)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def measure(self, *arguments: str, environ: dict = None):
        """Run the session measure for the test's wired folder with the arguments, and give the run."""
        return run_main(measure_session.main, list(arguments), {**(environ or ENTRY), WIRED_FOLDER_VARIABLE: str(self.wired)})

    def test_the_report_covers_the_main_session_the_workers_and_the_skills(self) -> None:
        code, out, _ = self.measure("--transcript", str(TRANSCRIPT))
        self.assertEqual(code, 0)
        worker = READER.read_thread(WORKER_TRANSCRIPT)
        for text in ("session sess1", token_weights(READER).text, "worker model", worker.model, "main context", "cache rewrites", "tool results (main)", "skills run: wrap x1", "read 2 times: /a.txt"):
            self.assertIn(text, out)

    def test_a_session_is_found_by_its_identifier_or_as_the_current_session(self) -> None:
        self.assertIn("session sess1", self.measure("--session", "sess1")[1])
        code, out, _ = run_main(measure_session.main, [], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: "sess1"})
        self.assertEqual(code, 0)
        self.assertIn("session sess1", out)

    def test_what_cannot_be_measured_exits_with_two_and_a_message(self) -> None:
        cases = {
            "is not a file": ["--transcript", str(TRANSCRIPT.with_name("missing.jsonl"))],
            "has read no transcript": ["--session", "sess9"],
            "current session is not known": [],
        }
        for message, arguments in cases.items():
            with self.subTest(message=message):
                code, out, error = self.measure(*arguments)
                self.assertEqual((code, out), (2, ""))
                self.assertIn(message, error)
        code, _, error = run_main(measure_session.main, [], {})
        self.assertEqual(code, 2)
        self.assertIn("No wired folder", error)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
