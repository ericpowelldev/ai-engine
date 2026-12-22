"""Tests of the audit items form and of reading a module's items file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.audit_items import AUDIT_ITEMS_FILE, audit_items_of, read_audit_items

# CORE - AUDIT ITEMS TESTS ---------------------------------------------------------------- #


class AuditItemsTest(unittest.TestCase):
    def test_items_in_the_form_are_kept_with_only_their_fields(self) -> None:
        good = {"name": "n", "question": "q?", "evidence": "quotes"}
        items, problems = audit_items_of([{**good, "extra": 1}, {"name": "n", "question": "q?"}, "text"])
        self.assertEqual(items, [good])
        self.assertEqual(len(problems), 2)
        self.assertEqual(audit_items_of({"name": "n"}), ([], ["the audit items are not a list"]))

    def test_an_item_may_state_the_one_target_that_it_judges(self) -> None:
        item = {"name": "n", "question": "q?", "evidence": "quotes"}
        items, problems = audit_items_of([{**item, "target": "module"}, {**item, "target": "engine"}, {**item, "target": "profile"}])
        self.assertEqual([kept["target"] for kept in items], ["module", "engine"])
        self.assertEqual(len(problems), 1)
        self.assertIn("target", problems[0])

    def test_a_module_s_items_file_is_read_and_a_missing_one_gives_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder)
            item = {"name": "n", "question": "q?", "evidence": "e"}
            self.assertEqual(read_audit_items(module), ([], []))
            (module / AUDIT_ITEMS_FILE).parent.mkdir()
            (module / AUDIT_ITEMS_FILE).write_text("not json", encoding="utf-8")
            self.assertEqual(len(read_audit_items(module)[1]), 1)
            (module / AUDIT_ITEMS_FILE).write_text(json.dumps([item]), encoding="utf-8")
            self.assertEqual(read_audit_items(module), ([item], []))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
