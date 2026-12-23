"""Tests of the audit exceptions form: the entries kept, the reading of a file, and the findings that an exception covers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE, exception_covers, exceptions_of, read_exceptions

# CONSTANTS ---------------------------------------------------------------- #

EXCEPTION = {"audit": "labels", "path": "docs/jars.md", "text": "the jar has the label of docs/shelf.md:12", "reason": "The shelf shows it."}

# CORE - AUDIT EXCEPTIONS TESTS ---------------------------------------------------------------- #


class AuditExceptionsTest(unittest.TestCase):
    def test_exceptions_in_the_form_are_kept_with_only_their_fields(self) -> None:
        without_file = {**EXCEPTION, "path": ""}
        self.assertEqual(exceptions_of([{**EXCEPTION, "line": 3}, without_file]), ([EXCEPTION, without_file], []))

    def test_an_exception_out_of_the_form_is_a_problem(self) -> None:
        wrong = [
            {**EXCEPTION, "reason": " "},
            {key: value for key, value in EXCEPTION.items() if key != "reason"},
            {**EXCEPTION, "text": ""},
            {**EXCEPTION, "audit": 3},
            {key: value for key, value in EXCEPTION.items() if key != "path"},
            {**EXCEPTION, "path": "../jars.md"},
            "labels",
        ]
        found, problems = exceptions_of(wrong)
        self.assertEqual(found, [])
        self.assertEqual(len(problems), len(wrong))
        self.assertEqual(len(exceptions_of(EXCEPTION)[1]), 1)

    def test_the_file_of_a_folder_is_read_and_a_missing_one_gives_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / AUDIT_EXCEPTIONS_FILE
            self.assertEqual(read_exceptions(Path(folder)), ([], []))
            path.parent.mkdir()
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(len(read_exceptions(Path(folder))[1]), 1)
            path.write_text(json.dumps([EXCEPTION]), encoding="utf-8")
            self.assertEqual(read_exceptions(Path(folder)), ([EXCEPTION], []))

    def test_an_exception_covers_its_finding_whatever_lines_the_message_names(self) -> None:
        for message in (EXCEPTION["text"], "the jar has the label of docs/shelf.md:90"):
            self.assertTrue(exception_covers(EXCEPTION, "labels", "docs/jars.md", message), message)

    def test_an_exception_covers_no_other_finding(self) -> None:
        text = EXCEPTION["text"]
        others = [
            ("lids", "docs/jars.md", text),
            ("labels", "docs/lids.md", text),
            ("labels", "", text),
            ("labels", "docs/jars.md", "the jar has the label of docs/cellar.md:12"),
            ("labels", "docs/jars.md", f"{text} and one more"),
            ("labels", "docs/jars.md", "the jar"),
        ]
        for audit, path, message in others:
            self.assertFalse(exception_covers(EXCEPTION, audit, path, message), (audit, path, message))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
