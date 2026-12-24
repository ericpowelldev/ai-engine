"""Tests of the usage report on a ledger collected from a fixture transcript: each table and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.sessions.flow import DEFAULT_FLOW

kit = load_python_file(Path(__file__).resolve().parents[1] / "usage_test_case.py", once=True)

usage_ledger = kit.usage_ledger
usage_report = kit.usage_report
ENTRY = kit.ENTRY
MODULE_FOLDER = kit.MODULE_FOLDER
REPORT_LABELS = kit.REPORT_LABELS
run_main = kit.run_main
write_ledger = kit.write_ledger
write_run_profile = kit.write_run_profile
write_wired_folder = kit.write_wired_folder

# CORE - TESTS ---------------------------------------------------------------- #


class UsageReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls._temporary.name)
        cls.folder = cls.root / "ledger"
        write_ledger(cls.folder)
        cls.wired = write_wired_folder(cls.root, cls.folder)
        cls.profiled = write_run_profile(cls.root)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def report(self, *arguments: str, environ: dict = None):
        """Run the usage report on the test's ledger with the arguments, and give the run."""
        return run_main(usage_report.main, ["--ledger", str(self.folder), *arguments], self.profiled if environ is None else environ)

    def test_the_default_table_has_a_header_and_one_row_per_session(self) -> None:
        code, out, _ = self.report()
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("Usage ledger"))
        self.assertIn("1 sessions, 2 prompts, 1 worker runs", lines[0])
        self.assertEqual(lines[2].split()[:3], ["session", "date", "profile"])
        self.assertEqual(lines[3].split()[:1], ["sess1"])
        self.assertIn(REPORT_LABELS["profile"], lines[3])

    def test_the_ledger_of_the_sessions_wired_folder_is_read_without_one_given(self) -> None:
        code, out, _ = run_main(usage_report.main, [], {**ENTRY, **self.profiled, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertEqual(code, 0)
        self.assertIn("1 sessions", out)
        self.assertEqual(run_main(usage_report.main, [], {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER.parent / "other-module"), WIRED_FOLDER_VARIABLE: str(self.wired)})[0], 2)

    def test_no_ledger_known_exits_with_two(self) -> None:
        code, out, error = run_main(usage_report.main, [], {})
        self.assertEqual((code, out), (2, ""))
        self.assertIn("No ledger", error)

    def test_each_table_names_what_it_groups(self) -> None:
        expected = {"skill": "wrap", "flow": REPORT_LABELS["flow"], "file": "/a.txt", "worker": "worker-sm", "trend": "2026-W"}
        for table, text in expected.items():
            with self.subTest(table=table):
                code, out, _ = self.report("--by", table)
                self.assertEqual(code, 0)
                self.assertIn(text, out)

    def test_a_line_with_no_flow_kept_and_a_line_of_default_count_in_one_row(self) -> None:
        lines = [{"flow": None}, {"flow": DEFAULT_FLOW}, {}]
        rows = [row.split()[:2] for row in usage_report.flow_table(lines, len(lines))]
        self.assertEqual([row for row in rows if row[0] == DEFAULT_FLOW], [[DEFAULT_FLOW, str(len(lines))]])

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

    def test_without_a_number_a_table_stops_at_the_profiles_limit_of_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            limited = write_run_profile(Path(temporary), {"script_output": {"usage_rows": 1}})
            rows = lambda *arguments: self.report("--by", "prompt", "--session", "sess", *arguments, environ=limited)[1].splitlines()[3:]
            self.assertEqual(len(rows()), 1)
            self.assertEqual(len(rows("--top", "2")), 2)

    def test_without_a_number_a_profile_that_is_not_known_exits_with_two(self) -> None:
        code, out, error = self.report(environ={})
        self.assertEqual((code, out), (2, ""))
        self.assertIn("no profile", error)
        self.assertEqual(self.report("--top", "1", environ={})[0], 0)

    def test_lines_that_do_not_parse_are_counted_and_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "ledger"
            write_ledger(folder)
            ledger = next(folder.glob(f"*/{usage_ledger.LEDGER_FILE_NAME}"))
            ledger.write_text(ledger.read_text(encoding="utf-8") + 'not json\n{"kind":"prompt"}\n', encoding="utf-8")
            code, out, _ = run_main(usage_report.main, ["--ledger", str(folder)], self.profiled)
            self.assertEqual(code, 0)
            self.assertIn("2 ledger lines did not parse and were skipped.", out)

    def test_the_ledgers_of_several_sessions_are_reported_together_within_the_days_asked_for(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "ledger"
            write_ledger(folder)
            first = next(folder.glob(f"*/{usage_ledger.LEDGER_FILE_NAME}"))
            line = json.loads(first.read_text(encoding="utf-8").splitlines()[0])
            line.update(session="other1", time="2025-06-01T09:00:00Z")
            second = folder / "100-other1" / usage_ledger.LEDGER_FILE_NAME
            second.parent.mkdir()
            second.write_text(json.dumps(line) + "\n", encoding="utf-8")
            everything = run_main(usage_report.main, ["--ledger", str(folder)], self.profiled)[1]
            self.assertIn("2 sessions, 3 prompts, 1 worker runs", everything)
            earlier = run_main(usage_report.main, ["--ledger", str(folder), "--until", "2025-12-31"], self.profiled)[1]
            self.assertIn("1 sessions, 1 prompts, 0 worker runs", earlier)

    def test_two_sessions_with_one_start_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "ledger"
            write_ledger(folder)
            ledger = next(folder.glob(f"*/{usage_ledger.LEDGER_FILE_NAME}"))
            first = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            first["session"] = "sess2"
            ledger.write_text(ledger.read_text(encoding="utf-8") + json.dumps(first) + "\n", encoding="utf-8")
            code, _, error = run_main(usage_report.main, ["--ledger", str(folder), "--session", "sess"], self.profiled)
            self.assertEqual(code, 2)
            self.assertIn("more than one session", error)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
