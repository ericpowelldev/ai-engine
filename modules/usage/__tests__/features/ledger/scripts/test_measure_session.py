"""Tests of the measure of one session on a ledger collected from a fixture transcript: found by its file, by its identifier, or as the current session."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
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
write_run_profile = kit.write_run_profile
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
        cls.entry = {**ENTRY, **write_run_profile(cls.root)}

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def measure(self, *arguments: str, environ: dict = None):
        """Run the session measure for the test's wired folder with the arguments, and give the run."""
        return run_main(measure_session.main, list(arguments), {**(environ or self.entry), WIRED_FOLDER_VARIABLE: str(self.wired)})

    def test_the_report_covers_the_main_session_the_workers_and_the_skills(self) -> None:
        code, out, _ = self.measure("--transcript", str(TRANSCRIPT))
        self.assertEqual(code, 0)
        worker = READER.read_thread(WORKER_TRANSCRIPT)
        for text in ("session sess1", token_weights(READER).text, "worker model", worker.model, "main context", "cache rewrites", "tool results (main)", "skills run: wrap x1", "read 2 times: /a.txt"):
            self.assertIn(text, out)

    def test_each_list_stops_at_the_profiles_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            # A session with two of each thing listed: two workers, two tools, and two files read twice.
            transcript = root / "sess2.jsonl"
            read = json.dumps({"kind": "read", "path": "/c.txt", "chars": 1})
            transcript.write_text(TRANSCRIPT.read_text(encoding="utf-8") + f"{read}\n{read}\n", encoding="utf-8")
            for worker in ("w1", "w2"):
                copy = READER.worker_transcript(transcript, worker)
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(WORKER_TRANSCRIPT.read_bytes())
            one = {name: 1 for name in ("usage_workers", "usage_tools", "usage_rereads")}
            limited = {**ENTRY, **write_run_profile(root, {"script_output": one})}
            out = self.measure("--transcript", str(transcript), environ=limited)[1]
        lines = out.splitlines()
        workers_start = next(index for index, line in enumerate(lines) if line.startswith("costliest workers"))
        tools_start = next(index for index, line in enumerate(lines) if line.startswith("tool results (main)"))
        self.assertEqual(lines.index("", workers_start) - workers_start - 1, 1)
        self.assertIn(" times: ", lines[tools_start + 2])
        self.assertEqual(sum(" times: " in line for line in lines), 1)
        self.assertIn("and 1 more files read more than once", out)

    def test_a_session_is_found_by_its_identifier_or_as_the_current_session(self) -> None:
        self.assertIn("session sess1", self.measure("--session", "sess1")[1])
        code, out, _ = run_main(measure_session.main, [], {**self.entry, WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: "sess1"})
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
