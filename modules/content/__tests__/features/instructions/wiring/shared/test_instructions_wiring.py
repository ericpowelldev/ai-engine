"""Test of wiring a temporary profile that loads this module, a fixture module with instructions, and the agent module of a brand, on a temporary engine root and a temporary home; of the documents that each agent role gets; and of the conditions in the instructions, which follow the options of the module that brought them."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional, Sequence

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile, wiring_file
from baseline.features.content.entry import Entry
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.documents.documents import read_document
from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "seed-library"
SHELF_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "shelf-library"
LABEL_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "label-library"
# A module whose documents go to one agent role each, but for one that goes to both.
ROTA_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "rota-library"
# A module that writes what is handed to other modules into the wired folder.
READER_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "wiring" / "shared" / "form-reader"
HANDED_FILE = "form-reader/handed.json"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)
PLAIN_STRETCH = "Label a packet with the plant's name.\n"
DATED_STRETCH = "Label a packet with the plant's name and the harvest year."

# VARIABLES ---------------------------------------------------------------- #

INSTRUCTIONS_TEXT = wiring_file(MODULE_FOLDER, "instructions", "shared", "instructions_text")
SEED_BODY = read_document(FIXTURE_MODULE / "content" / "instructions" / "instructions.md")[1].strip()
SHELF_BODY = read_document(SHELF_MODULE / "content" / "instructions" / "shelf.md")[1].strip()

# CORE - TESTS ---------------------------------------------------------------- #


class InstructionsWiringTest(unittest.TestCase):
    def wire(self, settings: dict, fixtures: Sequence[Path] = (FIXTURE_MODULE,), limits: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, options=settings),
            *(LoadedModule(fixture) for fixture in fixtures),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds", limits=limits).result

    def always_on_text(self, result: WireProfileResult) -> str:
        """Read the brand's always-on file, empty when it is not written."""
        path = result.wired_folder / INSTRUCTION_FILE
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_the_body_of_the_instructions_reaches_the_always_on_text_with_no_issue(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(SEED_BODY, text)
        self.assertNotIn("description:", text)

    def test_a_document_over_the_limit_of_its_pieces_is_an_issue_by_its_measured_load_and_stays(self) -> None:
        result = self.wire({}, limits={"instructions": {"always_on": 1}})
        self.assertIn(SEED_BODY, self.always_on_text(result))
        [issue] = result.issues.as_dicts()
        self.assertIn("the always_on of instructions", issue["message"])
        self.assertIn("over the soft cap of 1", issue["message"])

    def test_only_the_instructions_of_the_last_loaded_module_that_brings_any_are_handed(self) -> None:
        for fixtures, last_body, other_body in (((FIXTURE_MODULE, SHELF_MODULE), SHELF_BODY, SEED_BODY), ((SHELF_MODULE, FIXTURE_MODULE), SEED_BODY, SHELF_BODY)):
            with self.subTest(last=last_body.splitlines()[0]):
                result = self.wire({}, fixtures)
                self.assertEqual(result.issues.as_dicts(), [])
                text = self.always_on_text(result)
                self.assertIn(last_body, text)
                self.assertNotIn(other_body, text)


    def worker_parts(self, result: WireProfileResult) -> list:
        """Read the parts for a worker that the reader fixture wrote."""
        return json.loads((result.wired_folder / HANDED_FILE).read_text(encoding="utf-8"))[WORKER_PART]

    def test_a_document_goes_to_the_role_that_it_names_and_one_that_names_none_to_both(self) -> None:
        result = self.wire({}, (SHELF_MODULE, ROTA_MODULE, READER_MODULE))
        self.assertEqual(result.issues.as_dicts(), [])
        bodies = {path.stem: read_document(path)[1].strip() for path in (ROTA_MODULE / "content" / "instructions").glob("*.md")}
        text = self.always_on_text(result)
        self.assertTrue(bodies["bench"] in text and bodies["greeting"] in text)
        self.assertNotIn(bodies["packing"].splitlines()[0], text)
        [part] = self.worker_parts(result)
        self.assertEqual(part, build_worker_part("instructions", part["text"]))
        self.assertTrue(part["text"].startswith(f"{bodies['bench']}\n\n{bodies['packing'].splitlines()[0]}"))
        for left_out in (bodies["greeting"], SHELF_BODY, "<!-- when", "Write the order on the box."):
            self.assertNotIn(left_out, part["text"])
        self.assertIn("Put the slip on top.", part["text"])

    def test_the_last_module_is_decided_before_the_role(self) -> None:
        entries = [Entry("shelf", "shelves", {"body": "Shelve."}), Entry("packing", "rota", {"body": "Pack.", "wiring": {"agent_roles": [WORKERS_ROLE]}})]
        self.assertEqual(INSTRUCTIONS_TEXT.entries_for(entries, MAIN_ROLE), [])
        self.assertEqual(INSTRUCTIONS_TEXT.entries_for(entries, WORKERS_ROLE), entries[1:])
        self.assertEqual(INSTRUCTIONS_TEXT.entries_for([], MAIN_ROLE), [])


class InstructionsConditionsTest(unittest.TestCase):
    def wire(self, fixture_settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of the fixture module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER),
            LoadedModule(LABEL_MODULE, options=fixture_settings),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="labels").result

    def always_on_text(self, result: WireProfileResult) -> str:
        """Read the instruction file of a wiring."""
        return (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")

    def test_a_condition_on_an_option_at_its_default_keeps_its_stretch(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(PLAIN_STRETCH, text)
        self.assertNotIn(DATED_STRETCH, text)
        self.assertNotIn("<!-- when", text)

    def test_a_condition_on_an_option_set_in_the_profile_keeps_the_other_stretch(self) -> None:
        result = self.wire({"label_style": "dated"})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(DATED_STRETCH, text)
        self.assertNotIn(PLAIN_STRETCH, text)
        self.assertNotIn("<!-- when", text)


if __name__ == "__main__":
    unittest.main()
