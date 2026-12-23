"""Tests of the report's own logic: the part `issues`, the choice and the cut of the parts, the parts file, and the part of the entry documents."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from baseline.__tests__.engine_test_helpers import write_text
from lib.forms.orientation_report_part import build_script_part, build_text_part

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
REPORT_FOLDER = MODULE_FOLDER / "features" / "orientation"
LOG_NAME = "log.json"
START_FOLDER = "/srv/bakery"

# HELPERS ---------------------------------------------------------------- #


def report_file(name: str):
    """Import a file of the feature by its path in the feature's folder."""
    return import_module_file(REPORT_FOLDER / f"{name}.py")


def issue(number: int) -> dict:
    """Give a numbered issue."""
    return {"source": f"module m{number}", "message": f"problem {number}"}


# HELPERS - LOADED FILES ---------------------------------------------------------------- #

REPORT_TEXT = report_file("report_text")
PARTS_FILE = report_file("parts_file")
ENTRY_DOCUMENTS = report_file("scripts/entry_documents")

# CORE - TESTS ---------------------------------------------------------------- #


class IssuesPartTest(unittest.TestCase):
    def test_no_issue_gives_the_line_that_says_so(self) -> None:
        self.assertEqual(REPORT_TEXT.issues_part_text([]), REPORT_TEXT.NO_ISSUES_LINE)

    def test_each_distinct_issue_shows_once_in_its_first_order(self) -> None:
        text = REPORT_TEXT.issues_part_text([issue(2), issue(1), issue(2)])
        self.assertEqual(text.splitlines(), [REPORT_TEXT.ISSUES_NOTICE, "- module m2: problem 2", "- module m1: problem 1"])


class RenderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.parts = [{"name": "issues", "text": "No wiring issues."}, {"name": "notes", "text": "Bake."}, {"name": "empty", "text": "  \n"}]

    def test_every_part_with_a_text_shows_under_its_heading_after_the_header(self) -> None:
        report = REPORT_TEXT.render_report(self.parts, [], 0, LOG_NAME, START_FOLDER, 0)
        self.assertEqual(report, f"{REPORT_TEXT.header_text(START_FOLDER)}\n\n## issues\n\nNo wiring issues.\n\n## notes\n\nBake.")

    def test_the_header_names_the_working_folder_says_how_the_session_learns_it_and_shows_whatever_parts_show(self) -> None:
        header = REPORT_TEXT.header_text(START_FOLDER)
        self.assertEqual(header.splitlines()[0], REPORT_TEXT.REPORT_TITLE)
        self.assertIn(REPORT_TEXT.WORKING_FOLDER_LINE.format(folder=START_FOLDER), header.splitlines())
        self.assertIn(REPORT_TEXT.WORKING_FOLDER_NOTE, header.splitlines())
        self.assertTrue(REPORT_TEXT.render_report(self.parts, ["notes"], 0, LOG_NAME, START_FOLDER, 0).startswith(header))

    def test_the_named_parts_show_in_the_order_of_the_parts(self) -> None:
        report = REPORT_TEXT.render_report(self.parts, ["notes", "issues"], 0, LOG_NAME, START_FOLDER, 0)
        self.assertLess(report.index("## issues"), report.index("## notes"))
        self.assertEqual(REPORT_TEXT.render_report(self.parts, ["notes"], 0, LOG_NAME, START_FOLDER, 0).count("## "), 1)

    def test_a_part_over_the_limit_is_cut_to_it_with_the_notice(self) -> None:
        limit = len(REPORT_TEXT.CUT_NOTICE) + 5
        cut = REPORT_TEXT.cut_text("x" * (limit * 2), limit)
        self.assertEqual(len(cut), limit)
        self.assertTrue(cut.endswith(REPORT_TEXT.CUT_NOTICE))

    def test_a_limit_that_is_no_whole_number_above_zero_cuts_nothing(self) -> None:
        for limit in (0, -3, True, 2.5, None):
            self.assertEqual(REPORT_TEXT.cut_text("x" * 50, limit), "x" * 50)

    def test_the_issues_are_cut_by_whole_issues_with_the_count_left_out_and_the_log(self) -> None:
        text = REPORT_TEXT.issues_part_text([issue(number) for number in range(1, 30)])
        limit = len(text) // 2
        cut = REPORT_TEXT.cut_issues(text, limit, LOG_NAME)
        self.assertLessEqual(len(cut), limit)
        shown = [line for line in cut.splitlines() if line.startswith(REPORT_TEXT.ISSUE_LINE_START)]
        self.assertEqual(shown, text.splitlines()[1 : len(shown) + 1])
        self.assertIn(f"{29 - len(shown)} more wiring issues", cut)
        self.assertIn(LOG_NAME, cut)


class TotalLimitTest(unittest.TestCase):
    def setUp(self) -> None:
        self.parts = [{"name": "notes", "text": "Bake."}]
        self.report = REPORT_TEXT.render_report(self.parts, [], 0, LOG_NAME, START_FOLDER, 0)

    def noticed(self, report: str, limit: int) -> str:
        """Give a report with the line on its size below its header."""
        header = REPORT_TEXT.header_text(START_FOLDER)
        return f"{header}\n\n{REPORT_TEXT.TOTAL_NOTICE.format(size=len(report), limit=limit)}{report[len(header):]}"

    def test_a_report_within_or_at_the_limit_or_under_no_limit_is_unchanged(self) -> None:
        for limit in (len(self.report) + 1, len(self.report), 0, -3, True, None):
            self.assertEqual(REPORT_TEXT.render_report(self.parts, [], 0, LOG_NAME, START_FOLDER, limit), self.report)

    def test_a_report_over_the_limit_has_one_line_below_its_header_that_gives_its_size_and_the_limit(self) -> None:
        limit = len(self.report) - 1
        report = REPORT_TEXT.render_report(self.parts, [], 0, LOG_NAME, START_FOLDER, limit)
        self.assertEqual(report, self.noticed(self.report, limit))

    def test_the_size_is_that_of_the_report_after_a_part_is_cut_at_its_own_limit(self) -> None:
        part_limit = len(REPORT_TEXT.CUT_NOTICE) + 5
        parts = [{"name": "notes", "text": "x" * (part_limit * 2)}]
        cut = REPORT_TEXT.render_report(parts, [], part_limit, LOG_NAME, START_FOLDER, 0)
        limit = len(cut) - 1
        report = REPORT_TEXT.render_report(parts, [], part_limit, LOG_NAME, START_FOLDER, limit)
        self.assertEqual(report, self.noticed(cut, limit))
        self.assertIn(REPORT_TEXT.CUT_NOTICE, report)


class PartsFileTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_the_parts_file_reads_back_without_a_value_that_is_no_part(self) -> None:
        parts = [build_text_part("notes", "Bake."), build_script_part("greeting", "notes-module", "greet")]
        path = self.root / "parts.json"
        written = PARTS_FILE.ReportParts(parts + [{"name": "loose"}], ["notes"], 40, 90)
        write_text(path, PARTS_FILE.render_parts(written))
        self.assertEqual(PARTS_FILE.read_parts(path), PARTS_FILE.ReportParts(parts, ["notes"], 40, 90))

    def test_a_missing_or_unusable_limit_on_the_whole_report_is_no_limit(self) -> None:
        path = self.root / "parts.json"
        for data in ({"parts": []}, {"parts": [], "total_chars": "90"}, {"parts": [], "total_chars": True}):
            write_text(path, json.dumps(data))
            self.assertEqual(PARTS_FILE.read_parts(path).total_chars, PARTS_FILE.ReportParts().total_chars)

    def test_a_missing_or_unusable_parts_file_is_an_error(self) -> None:
        write_text(self.root / "list.json", json.dumps([]))
        for path in (self.root / "missing.json", self.root / "list.json"):
            with self.assertRaises(PARTS_FILE.PartsFileError):
                PARTS_FILE.read_parts(path)


class EntryDocumentsTest(unittest.TestCase):
    def test_only_the_existing_files_are_listed_once_in_the_order_named(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_text(os.path.join(folder, "B.md"), "b")
            write_text(os.path.join(folder, "A.md"), "a")
            text = ENTRY_DOCUMENTS.entry_documents_text(folder, ["B.md", "missing.md", "A.md", "B.md"])
            self.assertEqual(text.splitlines(), [ENTRY_DOCUMENTS.INTRODUCTION, f"- {Path(folder) / 'B.md'}", f"- {Path(folder) / 'A.md'}"])
            self.assertEqual(ENTRY_DOCUMENTS.entry_documents_text(folder, ["missing.md"]), "")


if __name__ == "__main__":
    unittest.main()
