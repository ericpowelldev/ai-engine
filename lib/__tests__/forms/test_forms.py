"""Tests of the neutral forms: each builder gives a value in its form, and each check refuses the values that are not."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.audit_items import AUDIT_ITEMS_FILE, audit_items_of, build_audit_item, read_audit_items
from lib.forms.entry_metadata import build_entry_metadata, entry_metadata_problem
from lib.forms.handed import handed_forms
from lib.forms.on_demand_pointers import build_on_demand_pointers, on_demand_pointers_problem
from lib.forms.orientation_report_part import (
    build_script_part,
    build_text_part,
    is_script_part,
    orientation_report_part_problem,
    script_part_line,
)
from lib.forms.outside_changes_claim import build_path_claim, build_pattern_claim, claim_covers, outside_changes_claim_problem
from lib.forms.status_line_part import build_status_line_part, status_line_part_problem
from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader, transcript_reader_for, transcript_reader_problem
from lib.forms.worker_part import WORKER_PART, build_worker_part, worker_part_problem
from lib.forms.worker_tiers import WORKER_TIERS, is_worker_tier, worker_tier_problem
from lib.runs.runs import run_line

# TYPES ---------------------------------------------------------------- #


class Handed:
    """Anything with `get`: the values handed under each name."""

    def __init__(self, values: dict) -> None:
        self.values = values

    def get(self, name: str):
        return self.values.get(name, [])


# CONSTANTS ---------------------------------------------------------------- #

ABSOLUTE_READER = str(Path(tempfile.gettempdir()).resolve() / "reader.py")

# CORE - HANDED VALUES ---------------------------------------------------------------- #


class HandedFormsTest(unittest.TestCase):
    def test_values_in_the_form_are_kept_in_order_and_each_other_is_a_problem(self) -> None:
        first, second = build_worker_part("glossary", "a"), build_worker_part("activities", "b")
        handoffs = Handed({WORKER_PART: [first, "text", {"content_type": "x"}, second]})
        values, problems = handed_forms(handoffs, WORKER_PART, worker_part_problem)
        self.assertEqual(values, [first, second])
        self.assertEqual(len(problems), 2)
        self.assertTrue(all(WORKER_PART in problem for problem in problems))

    def test_nothing_handed_gives_nothing(self) -> None:
        self.assertEqual(handed_forms(Handed({}), WORKER_PART, worker_part_problem), ([], []))


# CORE - PARTS ---------------------------------------------------------------- #


class PartsTest(unittest.TestCase):
    def test_parts_with_empty_or_missing_texts_are_refused(self) -> None:
        self.assertIsNone(worker_part_problem(build_worker_part("glossary", "text")))
        self.assertIsNone(status_line_part_problem(build_status_line_part("usage", "echo 1")))
        for value in ({"content_type": "glossary", "text": " "}, {"text": "a"}, ["glossary", "a"]):
            with self.subTest(value=value):
                self.assertIsNotNone(worker_part_problem(value))
        self.assertIsNotNone(status_line_part_problem({"name": "usage"}))

    def test_an_orientation_part_is_a_text_or_a_script(self) -> None:
        self.assertIsNone(orientation_report_part_problem(build_text_part("state", "")))
        self.assertIsNone(orientation_report_part_problem(build_script_part("predicted", "activities", "predict")))
        self.assertIsNone(orientation_report_part_problem({"name": "p", "module": "m", "script": "s"}))
        refused = (
            {"name": "p"},
            {"text": "a"},
            {"name": "p", "text": "a", "script": "s", "module": "m"},
            {"name": "p", "script": "s"},
            {"name": "p", "module": "m", "script": "s", "arguments": "--all"},
            {"name": "p", "module": "m", "script": "s", "arguments": [1]},
        )
        for value in refused:
            with self.subTest(value=value):
                self.assertIsNotNone(orientation_report_part_problem(value))

    def test_a_script_part_runs_with_the_session_s_folder_last(self) -> None:
        part = build_script_part("predicted", "activities", "predict", ["--limit", "2"])
        self.assertTrue(is_script_part(part))
        self.assertFalse(is_script_part(build_text_part("state", "x")))
        line = script_part_line("/engine", "/wired", part, "/work/a folder")
        self.assertEqual(line, run_line("/engine", "/wired", "activities", "predict", ["--limit", "2", "/work/a folder"]))


# CORE - ENTRIES AND AUDITS ---------------------------------------------------------------- #


class EntryMetadataTest(unittest.TestCase):
    def test_metadata_must_be_an_object_beside_three_texts(self) -> None:
        self.assertIsNone(entry_metadata_problem(build_entry_metadata("activities", "short", "rule", {"impact": 3})))
        self.assertIsNotNone(entry_metadata_problem({"content_type": "a", "name": "n", "kind": "rule", "metadata": []}))
        self.assertIsNotNone(entry_metadata_problem({"content_type": "a", "name": "n", "metadata": {}}))

    def test_the_built_metadata_is_a_copy(self) -> None:
        metadata = {"impact": 3}
        built = build_entry_metadata("activities", "short", "rule", metadata)
        metadata["impact"] = 9
        self.assertEqual(built["metadata"], {"impact": 3})


class AuditItemsTest(unittest.TestCase):
    def test_items_in_the_form_are_kept_with_only_their_fields(self) -> None:
        good = build_audit_item("n", "q?", "quotes")
        items, problems = audit_items_of([{**good, "extra": 1}, {"name": "n", "question": "q?"}, "text"])
        self.assertEqual(items, [good])
        self.assertEqual(len(problems), 2)
        self.assertEqual(audit_items_of({"name": "n"}), ([], ["the audit items are not a list"]))

    def test_a_module_s_items_file_is_read_and_a_missing_one_gives_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder)
            self.assertEqual(read_audit_items(module), ([], []))
            (module / AUDIT_ITEMS_FILE).parent.mkdir()
            (module / AUDIT_ITEMS_FILE).write_text("not json", encoding="utf-8")
            self.assertEqual(len(read_audit_items(module)[1]), 1)
            (module / AUDIT_ITEMS_FILE).write_text(json.dumps([build_audit_item("n", "q?", "e")]), encoding="utf-8")
            self.assertEqual(read_audit_items(module), ([build_audit_item("n", "q?", "e")], []))


# CORE - PLACES AND OPTIONS ---------------------------------------------------------------- #


class TranscriptReaderTest(unittest.TestCase):
    def test_the_path_must_be_absolute(self) -> None:
        self.assertIsNone(transcript_reader_problem(build_transcript_reader("zed", ABSOLUTE_READER)))
        self.assertIsNotNone(transcript_reader_problem(build_transcript_reader("zed", "reader.py")))
        self.assertIsNotNone(transcript_reader_problem({"path": ABSOLUTE_READER}))

    def test_the_last_reader_handed_for_the_brand_wins(self) -> None:
        later = build_transcript_reader("zed", ABSOLUTE_READER + "x")
        handoffs = Handed({TRANSCRIPT_READER: [build_transcript_reader("zed", ABSOLUTE_READER), build_transcript_reader("other", ABSOLUTE_READER), later]})
        self.assertEqual(transcript_reader_for(handoffs, "zed"), (later, None))
        value, problem = transcript_reader_for(handoffs, "missing")
        self.assertIsNone(value)
        self.assertIn("missing", problem)


class OnDemandPointersTest(unittest.TestCase):
    def test_the_line_may_be_empty_only_when_the_pointers_are_off(self) -> None:
        self.assertIsNone(on_demand_pointers_problem(build_on_demand_pointers(True, "Load it.")))
        self.assertIsNone(on_demand_pointers_problem(build_on_demand_pointers(False, "")))
        for value in ({"enabled": True, "line": ""}, {"enabled": "yes", "line": "a"}, {"enabled": False}, None):
            with self.subTest(value=value):
                self.assertIsNotNone(on_demand_pointers_problem(value))


class OutsideChangesClaimTest(unittest.TestCase):
    def test_a_claim_has_one_place_inside_the_wired_folder(self) -> None:
        self.assertIsNone(outside_changes_claim_problem(build_path_claim("values/state.json")))
        self.assertIsNone(outside_changes_claim_problem(build_pattern_claim("logs/*.json")))
        for value in ({"path": "a", "pattern": "b"}, {}, {"path": ""}, {"path": "/abs"}, {"pattern": "../up/*"}, "a"):
            with self.subTest(value=value):
                self.assertIsNotNone(outside_changes_claim_problem(value))

    def test_a_path_covers_its_file_and_a_pattern_its_matches(self) -> None:
        self.assertTrue(claim_covers(build_path_claim("values/state.json"), "values/state.json"))
        self.assertFalse(claim_covers(build_path_claim("values/state.json"), "values/other.json"))
        self.assertTrue(claim_covers(build_pattern_claim("logs/*.json"), "logs/deep/day.json"))
        self.assertFalse(claim_covers(build_pattern_claim("logs/*.json"), "logs/day.txt"))


class WorkerTiersTest(unittest.TestCase):
    def test_only_the_named_tiers_are_tiers(self) -> None:
        self.assertTrue(all(is_worker_tier(name) for name in WORKER_TIERS))
        self.assertFalse(is_worker_tier("middle"))
        self.assertFalse(is_worker_tier(None))
        self.assertIsNone(worker_tier_problem(WORKER_TIERS[0]))
        self.assertIn("middle", worker_tier_problem("middle"))


if __name__ == "__main__":
    unittest.main()
