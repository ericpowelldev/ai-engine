"""Tests of the gate's checks against an inventory and its ledgers, and of the run folder."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from lib.audits.gate import ANSWERED, DROPPED, KEPT, LEDGER_SUFFIX, NOT_IN_AREA, VERDICTS_FILE, check_gate, check_gate_files, parse_gate_arguments, passed_line, result_lines
from lib.audits.inventory import build_inventory, inventory_items, read_audited_files
from lib.audits.run_folder import make_run_folder
from lib.forms.audit_items import build_audit_item

# CONSTANTS ---------------------------------------------------------------- #

GUIDE_TEXT = "Count the till.\nCompare it with\nthe day's sales.\n"

# CORE - GATE ---------------------------------------------------------------- #


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.module = root / "module"
        self.module.mkdir()
        (self.module / "guide.md").write_text(GUIDE_TEXT, encoding="utf-8")
        self.ledgers = root / "ledgers"
        self.ledgers.mkdir()
        items = inventory_items([build_audit_item("clear", "Is it clear?", "a quote"), build_audit_item("tests", "Are there tests?", "a quote")], "shop")
        self.inventory = build_inventory(self.module, "shop", read_audited_files(self.module, [self.module / "guide.md"]), items, 1000)
        self.area = self.inventory["areas"][0]["id"]
        self.clear, self.tests = (item["id"] for item in items)

    def write_ledger(self, ledger: dict, verdicts: list) -> None:
        """Write the area's ledger and the verdicts."""
        (self.ledgers / f"{self.area}{LEDGER_SUFFIX}").write_text(json.dumps(ledger), encoding="utf-8")
        (self.ledgers / VERDICTS_FILE).write_text(json.dumps({"verdicts": verdicts}), encoding="utf-8")

    def full_ledger(self, **changes) -> dict:
        """Give a ledger that passes, with some of its parts changed."""
        ledger = {
            "files_read": [{"path": "guide.md", "first_line": 1, "last_line": 3}],
            "answers": [
                {"item": self.clear, "status": ANSWERED, "evidence": ["Compare it with the day's sales."]},
                {"item": self.tests, "status": NOT_IN_AREA, "reason": "no code here"},
            ],
            "findings": [{"id": "f1", "summary": "vague", "file": "guide.md", "quote": "Count the till."}],
        }
        return {**ledger, **changes}

    def refusals(self, ledger: dict, verdicts: list) -> list:
        """Run the gate on one ledger and its verdicts, giving the refusals."""
        self.write_ledger(ledger, verdicts)
        result, problem = check_gate(self.inventory, self.ledgers)
        self.assertIsNone(problem)
        return result.refusals

    def test_a_full_ledger_passes_with_its_counts_and_a_quote_across_lines_matches(self) -> None:
        self.write_ledger(self.full_ledger(), [{"finding": f"{self.area}/f1", "verdict": KEPT, "reason": "real"}])
        result, problem = check_gate(self.inventory, self.ledgers)
        self.assertIsNone(problem)
        self.assertEqual(result.refusals, [])
        self.assertEqual((result.areas, result.answers, result.kept), (1, 2, 1))
        self.assertIn(str(result.kept), passed_line(result))

    def test_a_missing_ledger_is_refused(self) -> None:
        result, _ = check_gate(self.inventory, self.ledgers)
        self.assertEqual(result.refusals, [f"{self.area}: no ledger"])

    def test_lines_not_read_in_full_are_refused(self) -> None:
        verdict = [{"finding": f"{self.area}/f1", "verdict": DROPPED, "reason": "not real"}]
        for files_read in ([{"path": "guide.md", "first_line": 1, "last_line": 2}], [], [{"path": "guide.md", "first_line": 3, "last_line": 1}]):
            with self.subTest(files_read=files_read):
                self.assertTrue(any("not read in full" in line for line in self.refusals(self.full_ledger(files_read=files_read), verdict)))

    def test_answers_without_evidence_or_reason_are_refused(self) -> None:
        verdict = [{"finding": f"{self.area}/f1", "verdict": KEPT, "reason": "real"}]
        cases = {
            "has no answer": [],
            "no quoted evidence": [{"item": self.clear, "status": ANSWERED, "evidence": []}, {"item": self.tests, "status": NOT_IN_AREA, "reason": "x"}],
            "do not hold": [{"item": self.clear, "status": ANSWERED, "evidence": ["Invented text"]}, {"item": self.tests, "status": NOT_IN_AREA, "reason": "x"}],
            "gives no reason": [{"item": self.clear, "status": ANSWERED, "evidence": ["Count"]}, {"item": self.tests, "status": NOT_IN_AREA}],
            "neither": [{"item": self.clear, "status": "maybe"}, {"item": self.tests, "status": NOT_IN_AREA, "reason": "x"}],
            "names no item": [{"item": "other:x", "status": NOT_IN_AREA, "reason": "x"}],
        }
        for expected, answers in cases.items():
            with self.subTest(expected=expected):
                self.assertTrue(any(expected in line for line in self.refusals(self.full_ledger(answers=answers), verdict)))

    def test_findings_need_their_fields_a_true_quote_and_a_verdict(self) -> None:
        verdict = [{"finding": f"{self.area}/f1", "verdict": KEPT, "reason": "real"}]
        incomplete = self.full_ledger(findings=[{"id": "f1", "summary": "vague"}])
        self.assertTrue(any("lacks an id" in line for line in self.refusals(incomplete, verdict)))
        false_quote = self.full_ledger(findings=[{"id": "f1", "summary": "s", "file": "guide.md", "quote": "Invented"}])
        self.assertTrue(any("do not hold" in line for line in self.refusals(false_quote, verdict)))
        self.assertTrue(any("no verdict" in line for line in self.refusals(self.full_ledger(), [])))
        bad_verdict = [{"finding": f"{self.area}/f1", "verdict": "maybe", "reason": "x"}]
        self.assertTrue(any("must be" in line for line in self.refusals(self.full_ledger(), bad_verdict)))

    def test_a_verdict_that_names_no_finding_is_refused(self) -> None:
        verdicts = [{"finding": f"{self.area}/f1", "verdict": KEPT, "reason": "real"}, {"finding": f"{self.area}/f9", "verdict": KEPT, "reason": "x"}]
        self.assertEqual(self.refusals(self.full_ledger(), verdicts), [f"verdicts: {self.area}/f9 names no finding of any ledger"])

    def test_an_inventory_that_is_none_or_a_missing_folder_is_a_problem(self) -> None:
        self.assertIsNotNone(check_gate({"areas": "x"}, self.ledgers)[1])
        self.assertIsNotNone(check_gate(self.inventory, self.ledgers / "missing")[1])

    def test_the_gate_reads_its_inventory_file_and_reports_its_lines(self) -> None:
        inventory_file = self.ledgers.parent / "inventory.json"
        result, problem = check_gate_files(inventory_file, self.ledgers)
        self.assertIsNone(result)
        self.assertIn(str(inventory_file), problem)
        inventory_file.write_text(json.dumps(self.inventory), encoding="utf-8")
        result, problem = check_gate_files(inventory_file, self.ledgers)
        self.assertEqual(result_lines(result), [f"{self.area}: no ledger"])
        self.write_ledger(self.full_ledger(), [{"finding": f"{self.area}/f1", "verdict": KEPT, "reason": "real"}])
        result, _problem = check_gate_files(inventory_file, self.ledgers)
        self.assertEqual(result_lines(result), [passed_line(result)])

    def test_the_command_line_names_the_inventory_and_the_ledgers(self) -> None:
        arguments = parse_gate_arguments("gate", ["inventory.json", "ledgers"])
        self.assertEqual((arguments.inventory, arguments.ledgers), ("inventory.json", "ledgers"))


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


if __name__ == "__main__":
    unittest.main()
