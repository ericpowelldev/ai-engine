"""Tests of the two reports on a ledger collected from a fixture transcript: each table of the usage report and its refusals, and the measure of one session found by its file, by its identifier, or as the current session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from baseline.launching.variables import ENTRY_NAME_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.values import SESSION_ID_VARIABLE
from lib.transcripts.readers import load_reader, token_weights

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LEDGER_FOLDER = MODULE_FOLDER / "utils" / "ledger"

collector = load_python_file(LEDGER_FOLDER / "collector.py", once=True)
measure_session = load_python_file(LEDGER_FOLDER / "measure_session.py", once=True)
usage_ledger = load_python_file(LEDGER_FOLDER / "usage_ledger.py", once=True)
usage_report = load_python_file(LEDGER_FOLDER / "usage_report.py", once=True)
usage_settings = load_python_file(LEDGER_FOLDER / "usage_settings.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "ledger"
READER_FILE = FIXTURES / "fixture_reader.py"
READER = load_reader(READER_FILE)
TRANSCRIPT = FIXTURES / "sess1.jsonl"
WORKER_TRANSCRIPT = READER.worker_transcript(TRANSCRIPT, "w1")
NOW = datetime(2026, 3, 4, 12, 0, 0, tzinfo=timezone.utc)
LOCK_WAIT = 5.0
LABELS = {"profile": "orchard", "project": None, "flow": "build"}
# The entry name that the scripts are started under, and its variable as `run.sh run` sets it.
ENTRY_NAME = "usage-entry"
ENTRY = {ENTRY_NAME_VARIABLE: ENTRY_NAME}

# HELPERS ---------------------------------------------------------------- #


def run_main(main, argv: list, environ: dict):
    """Run a report's main with its output captured, giving the exit code, the output, and the error output."""
    out, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
        code = main(argv, environ)
    return code, out.getvalue(), error.getvalue()


def write_ledger(folder: Path) -> None:
    """Collect the fixture session into a ledger: its prompts, then its worker."""
    worker = READER.read_thread(WORKER_TRANSCRIPT)
    for run in (
        collector.UsageRun(session="sess1", turn_end=True, transcript=TRANSCRIPT, labels=LABELS, now=NOW),
        collector.UsageRun(
            session="sess1",
            turn_end=False,
            transcript=TRANSCRIPT,
            labels=LABELS,
            worker_transcript=WORKER_TRANSCRIPT,
            worker_id="w1",
            worker_type=worker.agent_type,
            launch_id=worker.launch_id,
            now=NOW,
        ),
    ):
        collector.collect(run, READER.read_increment, folder, LOCK_WAIT)


def write_wired_folder(root: Path, ledger: Path) -> Path:
    """Write a wired folder whose usage settings of the entry name the ledger and the fixture reader."""
    wired = root / "wired"
    path = wired / usage_settings.settings_path(ENTRY_NAME)
    path.parent.mkdir(parents=True)
    path.write_text(usage_settings.render_usage_settings(ledger, str(root / "state"), str(READER_FILE), "orchard", ""), encoding="utf-8")
    return wired


# CORE - USAGE REPORT ---------------------------------------------------------------- #


class UsageReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls._temporary.name)
        cls.folder = cls.root / "ledger"
        write_ledger(cls.folder)
        cls.wired = write_wired_folder(cls.root, cls.folder)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def report(self, *arguments: str, environ: dict = None):
        """Run the usage report on the test's ledger with the arguments, and give the run."""
        return run_main(usage_report.main, ["--ledger", str(self.folder), *arguments], environ or {})

    def test_the_default_table_has_a_header_and_one_row_per_session(self) -> None:
        code, out, _ = self.report()
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("Usage ledger"))
        self.assertIn("1 sessions, 2 prompts, 1 worker runs", lines[0])
        self.assertEqual(lines[2].split()[:3], ["session", "date", "profile"])
        self.assertEqual(lines[3].split()[:1], ["sess1"])
        self.assertIn(LABELS["profile"], lines[3])

    def test_the_ledger_of_the_sessions_wired_folder_is_read_without_one_given(self) -> None:
        code, out, _ = run_main(usage_report.main, [], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertEqual(code, 0)
        self.assertIn("1 sessions", out)
        self.assertEqual(run_main(usage_report.main, [], {ENTRY_NAME_VARIABLE: "other-entry", WIRED_FOLDER_VARIABLE: str(self.wired)})[0], 2)

    def test_no_ledger_known_exits_with_two(self) -> None:
        code, out, error = run_main(usage_report.main, [], {})
        self.assertEqual((code, out), (2, ""))
        self.assertIn("No ledger", error)

    def test_each_table_names_what_it_groups(self) -> None:
        expected = {"procedure": "wrap", "flow": LABELS["flow"], "file": "/a.txt", "worker": "worker-sm", "trend": "2026-W"}
        for table, text in expected.items():
            with self.subTest(table=table):
                code, out, _ = self.report("--by", table)
                self.assertEqual(code, 0)
                self.assertIn(text, out)

    def test_the_prompt_table_lists_the_prompts_of_one_session_by_the_start_of_its_id(self) -> None:
        code, out, _ = self.report("--by", "prompt", "--session", "sess")
        self.assertEqual(code, 0)
        self.assertEqual([row.split()[0] for row in out.splitlines()[3:]], ["1", "2"])

    def test_the_prompt_table_needs_a_session(self) -> None:
        code, out, error = self.report("--by", "prompt")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--session", error)

    def test_a_range_without_lines_says_so_and_still_succeeds(self) -> None:
        code, out, _ = self.report("--since", "2099-01-01")
        self.assertEqual(code, 0)
        self.assertIn("No usage is recorded", out)

    def test_a_bad_option_exits_with_two(self) -> None:
        self.assertEqual(self.report("--top", "0")[0], 2)
        self.assertEqual(self.report("--by", "nothing")[0], 2)

    def test_lines_that_do_not_parse_are_counted_and_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "ledger"
            write_ledger(folder)
            ledger = next(folder.glob(f"*{usage_ledger.LEDGER_SUFFIX}"))
            ledger.write_text(ledger.read_text(encoding="utf-8") + 'not json\n{"kind":"prompt"}\n', encoding="utf-8")
            code, out, _ = run_main(usage_report.main, ["--ledger", str(folder)], {})
            self.assertEqual(code, 0)
            self.assertIn("2 ledger lines did not parse and were skipped.", out)

    def test_two_sessions_with_one_start_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "ledger"
            write_ledger(folder)
            ledger = next(folder.glob(f"*{usage_ledger.LEDGER_SUFFIX}"))
            first = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            first["session"] = "sess2"
            ledger.write_text(ledger.read_text(encoding="utf-8") + json.dumps(first) + "\n", encoding="utf-8")
            code, _, error = run_main(usage_report.main, ["--ledger", str(folder), "--session", "sess"], {})
            self.assertEqual(code, 2)
            self.assertIn("more than one session", error)


# CORE - MEASURE SESSION ---------------------------------------------------------------- #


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
        return run_main(measure_session.main, ["--wired", str(self.wired), *arguments], environ or ENTRY)

    def test_the_report_covers_the_main_session_the_workers_and_the_procedures(self) -> None:
        code, out, _ = self.measure("--transcript", str(TRANSCRIPT))
        self.assertEqual(code, 0)
        worker = READER.read_thread(WORKER_TRANSCRIPT)
        for text in ("session sess1", token_weights(READER).text, "worker model", worker.model, "main context", "cache rewrites", "tool results (main)", "procedures run: wrap x1", "read 2 times: /a.txt"):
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


if __name__ == "__main__":
    unittest.main()
