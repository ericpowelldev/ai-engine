"""Tests of the texts of the request reminders: a wiring run of a temporary profile that loads this module, two fixture modules with reminders, and an agent module, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, module_source, stock_brand, wire_temporary_profile, wiring_file, write_agent_module
from baseline.features.wiring.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "reminders" / "wiring" / "shared"
ALLOTMENT = FIXTURES / "allotment"
ORCHARD = FIXTURES / "orchard"
BRAND = stock_brand()
# A brand that the module has no wiring for.
UNWIRED_BRAND = "scarecrow"

# VARIABLES ---------------------------------------------------------------- #

TEXTS = wiring_file(MODULE_FOLDER, "reminders", "shared", "reminder_texts")

# CORE - TESTS ---------------------------------------------------------------- #


class ReminderTextsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, fixtures: List[Path], brand: str = BRAND, total: Optional[int] = None) -> WireProfileResult:
        """Wire the profile with the fixture modules, with the given cap on the number of reminders."""
        options = None if total is None else {"limits": {TEXTS.CONTENT_TYPE: {TEXTS.TOTAL_LIMIT: total}}}
        agent = agent_module_folder(brand) if brand == BRAND else write_agent_module(self.root / "agents", brand)
        modules = [LoadedModule(MODULE_FOLDER, options=options), *(LoadedModule(folder) for folder in fixtures), LoadedModule(agent)]
        return wire_temporary_profile(self.root, brand, modules, profile_name="garden").result

    def note_files(self, result: WireProfileResult) -> List[str]:
        """List the written note files."""
        return [path for path in files_under(result.wired_folder) if Path(path).name == TEXTS.REMINDERS_FILE_NAME]

    def note_lines(self, result: WireProfileResult) -> List[str]:
        """Give the lines of the one written note file."""
        [path] = self.note_files(result)
        return (result.wired_folder / path).read_text(encoding="utf-8").splitlines()

    def guidance_pieces(self, result: WireProfileResult) -> List[dict]:
        """Give the pieces of the module's always-on text that the fixture reader recorded."""
        handed = json.loads((result.wired_folder / "orchard" / "handed.json").read_text(encoding="utf-8"))
        return [piece for piece in handed["pieces"] if piece["text"].startswith(TEXTS.GUIDANCE_HEADING)]

    def messages(self, result: WireProfileResult) -> List[str]:
        """Give the messages of this module's wiring issues."""
        return [issue["message"] for issue in result.issues.as_dicts() if issue["source"] == module_source(MODULE_FOLDER)]

    def test_the_note_holds_the_main_sessions_reminders_with_a_later_module_replacing_one_of_the_same_name(self) -> None:
        result = self.wire([ALLOTMENT, ORCHARD])
        self.assertEqual(self.messages(result), [])
        label, *lines = self.note_lines(result)
        self.assertEqual(label, TEXTS.NOTE_LABEL)
        self.assertEqual(sorted(lines), ["- Prune after the frost.", "- Water the trees at dusk.", "- Weed before you sow."])
        self.assertLess(lines.index("- Weed before you sow."), lines.index("- Prune after the frost."))
        self.assertEqual(len(self.guidance_pieces(result)), 1)

    def test_reminders_over_the_cap_on_their_number_warn_and_all_stay_and_a_workers_one_is_not_counted(self) -> None:
        result = self.wire([ALLOTMENT, ORCHARD], total=2)
        [message] = self.messages(result)
        self.assertIn("3 reminders, over the soft cap of 2", message)
        self.assertEqual(len(self.note_lines(result)), 4)

    def test_no_reminder_writes_nothing(self) -> None:
        result = self.wire([])
        self.assertEqual(self.messages(result), [])
        self.assertEqual(self.note_files(result), [])

    def test_a_brand_without_wiring_gets_an_issue_and_no_piece(self) -> None:
        result = self.wire([ALLOTMENT, ORCHARD], brand=UNWIRED_BRAND)
        [message] = self.messages(result)
        self.assertIn(UNWIRED_BRAND, message)
        self.assertEqual(self.guidance_pieces(result), [])


if __name__ == "__main__":
    unittest.main()
