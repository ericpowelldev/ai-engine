"""Tests of the validator of request reminders."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
TEXT_CAP = 20
LIMITS = {"text_chars": TEXT_CAP}

# VARIABLES ---------------------------------------------------------------- #

VALIDATOR = import_module_file(MODULE_FOLDER / "features" / "reminders" / "validate.py")

# CORE - TESTS ---------------------------------------------------------------- #


class ValidateTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "garden.json"

    def validate(self, *reminders: object):
        """Validate a document of the given reminders, giving its entries and its problems."""
        write_json(self.path, {"reminders": list(reminders)})
        return VALIDATOR.validate(self.path, LIMITS)

    def test_a_good_file_gives_one_entry_per_reminder_in_file_order(self) -> None:
        entries, problems = self.validate({"name": "water", "text": " Water early. "}, {"name": "weed-2", "text": "Weed often.", "wiring": {"agent_roles": ["main"]}})
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["water", "weed-2"])
        self.assertEqual(entries[0]["fields"], {"text": "Water early.", "wiring": {}})
        self.assertEqual(entries[1]["fields"]["wiring"], {"agent_roles": ["main"]})

    def test_each_fault_leaves_its_reminder_out_and_keeps_the_others(self) -> None:
        good = {"name": "water", "text": "Water early."}
        for fault in (
            "text alone",
            {"text": "No name."},
            {"name": "Bad Name", "text": "Text."},
            {"name": "two--hyphens", "text": "Text."},
            {"name": "empty", "text": " "},
            {"name": "number", "text": 3},
            {"name": "lines", "text": "One.\nTwo."},
            {"name": "routed", "text": "Text.", "wiring": []},
        ):
            with self.subTest(fault=fault):
                entries, problems = self.validate(fault, good)
                self.assertEqual([entry["name"] for entry in entries], ["water"])
                self.assertEqual(len(problems), 1)

    def test_a_name_used_twice_keeps_the_first(self) -> None:
        entries, problems = self.validate({"name": "water", "text": "First."}, {"name": "water", "text": "Second."})
        self.assertEqual([entry["fields"]["text"] for entry in entries], ["First."])
        self.assertIn("used twice", problems[0])

    def test_a_text_over_its_cap_and_bad_metadata_are_reported_and_the_reminder_stays(self) -> None:
        entries, problems = self.validate({"name": "water", "text": "w" * (TEXT_CAP + 1)}, {"name": "weed", "text": "Weed.", "metadata": "old"})
        self.assertEqual([entry["name"] for entry in entries], ["water", "weed"])
        self.assertEqual(len(problems), 2)
        self.assertIn(f"over the soft cap of {TEXT_CAP}", problems[0])
        self.assertIn("metadata", problems[1])

    def test_a_file_of_the_wrong_form_gives_no_entry_and_one_problem(self) -> None:
        for text in ("not json", "[]", '{"reminders": {}}'):
            with self.subTest(text=text):
                write_text(self.path, text)
                entries, problems = VALIDATOR.validate(self.path, LIMITS)
                self.assertEqual((entries, len(problems)), ([], 1))


if __name__ == "__main__":
    unittest.main()
