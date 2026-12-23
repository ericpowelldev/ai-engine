"""Tests of the audit items form and of reading a module's items file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.audit_items import AUDIT_ITEMS_FILE, JUDGED, SCRIPTED, UNCHECKED, audit_items_of, item_kinds, read_audit_items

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

    def test_an_item_of_each_kind_is_kept_whole(self) -> None:
        guards = {"principle": "Label the jars", "target": "module"}
        items = [
            {"name": "s", "audit": "labels", **guards},
            {"name": "j", "question": "q?", "evidence": "e", "pack": "jars", **guards},
            {"name": "u", "unchecked": "Nothing can tell.", **guards},
        ]
        self.assertEqual(audit_items_of(items), (items, []))
        self.assertEqual([item_kinds(item) for item in items], [[SCRIPTED], [JUDGED], [UNCHECKED]])

    def test_an_item_of_no_kind_of_two_kinds_or_with_a_wrong_field_is_a_problem(self) -> None:
        judged = {"name": "j", "question": "q?", "evidence": "e"}
        wrong = [
            {"name": "n", "principle": "Label the jars"},
            {**judged, "audit": "labels"},
            {"name": "n", "audit": "labels", "evidence": "e"},
            {"name": "n", "audit": "labels", "unchecked": "why"},
            {"name": "n", "audit": " "},
            {"name": "n", "unchecked": ""},
            {"name": "n", "audit": "labels", "pack": "jars"},
            {**judged, "pack": 3},
            {**judged, "principle": ""},
            {"audit": "labels"},
        ]
        items, problems = audit_items_of(wrong)
        self.assertEqual(items, [])
        self.assertEqual(len(problems), len(wrong))

    def test_only_a_judged_item_states_what_it_opens_and_only_in_known_values(self) -> None:
        judged = {"name": "j", "question": "q?", "evidence": "e"}
        kept = {**judged, "opens": ["callers"]}
        wrong = [{**judged, "opens": []}, {**judged, "opens": "callers"}, {**judged, "opens": ["moon"]}, {**judged, "opens": [3]}, {"name": "s", "audit": "labels", "opens": ["callers"]}]
        items, problems = audit_items_of([kept, *wrong])
        self.assertEqual(items, [kept])
        self.assertEqual(len(problems), len(wrong))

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
