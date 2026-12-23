"""Tests of the exceptions of a target in a run of its audits: what they cover, what stays open, and which of them are reported themselves."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path
from typing import List, Mapping, Sequence

from baseline.features.modules.module_code import import_module_file
from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE
from lib.forms.audit_planted import AUDIT_PLANTED_FILE

AUDIT_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits"

audit_context = import_module_file(AUDIT_FOLDER / "audit_context.py")
exceptions = import_module_file(AUDIT_FOLDER / "exceptions.py")
findings = import_module_file(AUDIT_FOLDER / "rules" / "findings.py")
runner = import_module_file(AUDIT_FOLDER / "runner.py")
target = import_module_file(AUDIT_FOLDER / "target.py")

# CONSTANTS ---------------------------------------------------------------- #

OVEN = findings.Finding("work_markers", "docs/oven.md", 4, "the marker marks unfinished work, as in docs/rack.md:9")
RACK = findings.Finding("writing", "docs/rack.md", 2, "a long dash")
WHOLE = findings.Finding("validity", "", 0, "the module does not load")

# HELPERS ---------------------------------------------------------------- #


def exception_for(finding: findings.Finding, reason: str = "The oven is read alone.", **changed: str) -> dict:
    """Give the exception that covers a finding, with some of its fields changed."""
    return {"audit": finding.audit, "path": finding.path, "text": finding.message, "reason": reason, **changed}


# CORE - TESTS ---------------------------------------------------------------- #


class ExceptionsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.shop = Path(temporary.name).resolve() / "shop"
        (self.shop / "audit").mkdir(parents=True)
        (self.shop / "docs").mkdir()
        (self.shop / "module.json").write_text('{"name": "shop"}\n', encoding="utf-8")

    def apply(self, found: Sequence[findings.Finding], entries: List[dict], *, whole: Mapping[str, bool] = {}, limits: Sequence[str] = (), is_engine: bool = False, is_full: bool = False):
        """Apply the exceptions to a run of the audits `work_markers`, `writing`, and `validity` that found the findings."""
        (self.shop / AUDIT_EXCEPTIONS_FILE).write_text(json.dumps(entries), encoding="utf-8")
        context = audit_context.AuditContext(target.AuditTarget(self.shop, "shop", is_engine), self.shop, None, 1, "", tuple(self.shop / limit for limit in limits))
        results = {name: runner.AuditResult([finding for finding in found if finding.audit == name], whole.get(name, True)) for name in ("work_markers", "writing", "validity")}
        return runner.apply_exceptions(results, context, is_full)

    def test_an_exception_covers_its_finding_wherever_its_lines_are_and_no_other(self) -> None:
        moved = {"text": OVEN.message.replace(":9", ":30")}
        run = self.apply([OVEN, RACK, WHOLE], [exception_for(OVEN, **moved), exception_for(WHOLE)])
        self.assertEqual(run.findings, [RACK])
        self.assertEqual([covered.finding for covered in run.covered], [OVEN, WHOLE])
        self.assertFalse(any(covered.is_open for covered in run.covered))

    def test_a_finding_whose_reason_says_so_stays_open(self) -> None:
        run = self.apply([OVEN, RACK], [exception_for(OVEN, "Open: the oven has no plan."), exception_for(RACK)])
        self.assertEqual((run.findings, [covered.is_open for covered in run.covered]), ([], [True, False]))

    def test_a_target_in_the_engine_takes_the_engines_exceptions_about_its_files_and_reports_none_of_them(self) -> None:
        engine = self.shop.parent / "engine"
        for place, is_covered in (("baseline", True), ("examples/shops/bakery", True), ("modules/bakery", False)):
            folder = engine / place
            folder.mkdir(parents=True)
            (engine / "audit").mkdir(exist_ok=True)
            stated = [exception_for(OVEN, path=f"{place}/{OVEN.path}"), exception_for(RACK, path=f"{place}-more/{RACK.path}"), exception_for(RACK, path=f"{place}/docs/shelf.md")]
            (engine / AUDIT_EXCEPTIONS_FILE).write_text(json.dumps(stated), encoding="utf-8")
            context = audit_context.AuditContext(target.AuditTarget(folder, "shop"), engine, None, 1)
            results = {name: runner.AuditResult([finding for finding in (OVEN, RACK) if finding.audit == name], True) for name in ("work_markers", "writing")}
            with self.subTest(place=place):
                run = runner.apply_exceptions(results, context, True)
                self.assertEqual((run.findings, [covered.finding for covered in run.covered]), ([RACK], [OVEN]) if is_covered else ([OVEN, RACK], []))

    def test_an_exception_that_covers_nothing_is_reported_once(self) -> None:
        run = self.apply([OVEN], [exception_for(OVEN), exception_for(RACK)])
        self.assertEqual([(finding.audit, finding.path) for finding in run.findings], [(exceptions.EXCEPTIONS, AUDIT_EXCEPTIONS_FILE.as_posix())])
        self.assertIn(RACK.path, run.findings[0].message)

    def test_an_exception_that_the_run_did_not_judge_is_not_reported(self) -> None:
        for case, entry, chosen in (
            ("an audit that did not run", exception_for(RACK, audit="tests"), {}),
            ("an audit that could not judge everything", exception_for(RACK), {"whole": {"writing": False}}),
            ("a file outside the limits", exception_for(RACK), {"limits": ["docs/oven.md"]}),
        ):
            with self.subTest(case=case):
                self.assertEqual(self.apply([], [entry], **chosen).findings, [])
        self.assertEqual(len(self.apply([], [exception_for(RACK)], limits=["docs"]).findings), 1)
        self.assertEqual(len(self.apply([], [exception_for(WHOLE)], limits=["docs"]).findings), 1)

    def test_only_a_full_run_reports_an_exception_that_names_no_audit(self) -> None:
        entry = exception_for(RACK, audit="spelling")
        self.assertEqual(self.apply([], [entry]).findings, [])
        found = self.apply([], [entry], is_full=True).findings
        self.assertEqual(len(found), 1)
        self.assertIn("spelling", found[0].message)

    def test_an_entry_out_of_form_is_reported_here_for_the_engine_and_left_to_layout_for_a_module(self) -> None:
        self.assertEqual(len(self.apply([], [{"audit": "writing"}], is_engine=True).findings), 1)
        self.assertEqual(self.apply([], [{"audit": "writing"}]).findings, [])

    def test_an_audit_that_breaks_or_names_no_file_did_not_judge_everything(self) -> None:
        context = audit_context.AuditContext(target.AuditTarget(self.shop, "shop"), self.shop, None, 1)

        def breaks(_context) -> List[findings.Finding]:
            """Break as an audit can."""
            raise OSError("no oven")

        self.assertFalse(runner.run_audit("writing", breaks, context).is_whole)
        self.assertFalse(runner.run_audit("writing", lambda _context: [findings.Finding("writing", "", 0, "the skills were not checked")], context).is_whole)
        self.assertTrue(runner.run_audit("writing", lambda _context: [RACK], context).is_whole)
        self.assertFalse(runner.run_audit("validity", lambda _context: [WHOLE], context).is_whole)

    def test_only_the_audits_of_people_and_machines_read_the_files_set_apart(self) -> None:
        mail = "@".join(("someone", "planted-mail.net"))
        home = "/".join(("", "Users", "someone", "notes"))
        (self.shop / "features" / "till" / "wiring" / "brandx").mkdir(parents=True)
        text = f"brandx {mail} {home} one {chr(0x2014)} two " + "TO" "DO"
        for file in (AUDIT_EXCEPTIONS_FILE, AUDIT_PLANTED_FILE):
            (self.shop / file).write_text(text + "\n", encoding="utf-8")
        run, problem = runner.run_audits(self.shop, ("brand_words", "machine_paths", "personal_data", "work_markers", "writing"), {})
        self.assertIsNotNone(run, problem)
        expected = [(audit, file.as_posix()) for audit in ("machine_paths", "personal_data") for file in (AUDIT_EXCEPTIONS_FILE, AUDIT_PLANTED_FILE)]
        self.assertEqual([(finding.audit, finding.path) for finding in run.findings], expected)


if __name__ == "__main__":
    unittest.main()
