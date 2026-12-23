"""Tests of wiring a temporary profile that loads the module flows, a fixture module with flows, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, amendment_added_text, files_under, stock_brand, wire_temporary_profile, wired_skill_text
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import read_places
from baseline.features.wired_folder.writer import PART_BODY
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.documents.copies import DocumentCopy
from lib.documents.documents import read_document
from lib.forms.orientation_report_part import is_script_part
from lib.names.names import path_key
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = stock_brand()
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "flows" / "wiring"
FLOWS_MODULE = FIXTURES / BRAND / "bakery-orders"
READER_MODULE = FIXTURES / "shared" / "report-reader"
NOTES_MODULE = FIXTURES / "shared" / "order-notes"
ORDER_FLOW = FLOWS_MODULE / "content" / "flows" / "order"
NOTES_AMENDMENTS = NOTES_MODULE / "content" / "amendments" / ORDER_FLOW.name
MODULE_JSON = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))
PARTS_FILE = "report-parts.json"

# VARIABLES ---------------------------------------------------------------- #

WIRING_FOLDER = MODULE_FOLDER / "features" / "flows" / "wiring" / "shared"
FLOW_SKILLS = import_module_file(WIRING_FOLDER / "flow_skills.py")
FLOW_FILES = import_module_file(WIRING_FOLDER / "flow_files.py")
FLOW_PARTS = import_module_file(WIRING_FOLDER / "flow_parts.py")

# HELPERS ---------------------------------------------------------------- #


def documents_of(result: WireProfileResult) -> str:
    """Give the place of the copies of the fixture flow's documents in the wired folder."""
    return f"{read_places(result.wired_folder).wired_documents_folder(path_key(FLOWS_MODULE))}/flows/order"


# CORE - TESTS ---------------------------------------------------------------- #


class DocumentLoadTest(unittest.TestCase):
    def test_every_document_of_a_flow_is_measured_as_a_body_of_its_module(self) -> None:
        for name in ("start", "end", "pricing-notes"):
            load = FLOW_FILES.document_load(SimpleNamespace(module="bakery"), DocumentCopy(f"{name}.md", f"{name}.md", "\n Text of a document. \n"))
            self.assertEqual((load.part, load.module, load.text), (PART_BODY, "bakery", "Text of a document."))


class FlowsWiringTest(unittest.TestCase):
    def wire(self, fixtures: List[Path], flows_options: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with this module, the given fixture modules, and the agent module installing no plugin, keeping the temporary engine root."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, options=flows_options or {}),
            *(LoadedModule(fixture) for fixture in fixtures),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        wiring = wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules)
        self.engine = wiring.engine
        return wiring.result

    def keep_command(self, result: WireProfileResult, flow: str) -> str:
        """Give the command that keeps a flow, as this module's skills write it."""
        return run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, "select", [flow])

    def test_a_flow_becomes_its_skill_its_skills_and_the_copies_of_its_documents(self) -> None:
        result = self.wire([FLOWS_MODULE])
        self.assertEqual(result.issues.as_dicts(), [])
        copies = result.wired_folder / documents_of(result)
        notes, slip = copies / "pricing-notes.md", copies / "skills" / "take" / "slip.md"
        flow = wired_skill_text(result, "flow-order")
        for expected in (f"`{notes}`", f"]({notes}#bulk)", "`ledger.md`", f"`{copies}/start.md`", f"`{copies}/end.md`", self.keep_command(result, "order")):
            self.assertIn(expected, flow)
        self.assertTrue(flow.rstrip().endswith(FLOW_SKILLS.WINS_LINE))
        take = wired_skill_text(result, "order-take")
        for expected in ("the customer's name", f"`{notes}`", f"has {notes} too", f"`{slip}`", self.keep_command(result, "order")):
            self.assertIn(expected, take)
        self.assertIn(f"see {notes}, then", (copies / "start.md").read_text(encoding="utf-8"))
        self.assertIn(f"`{notes}`", slip.read_text(encoding="utf-8"))
        self.assertIn("allowed-tools", wired_skill_text(result, "order-bake"))
        wired_skill_text(result, "order-pack")
        self.assertFalse(any("sweep" in path or "catering" in path for path in files_under(result.wired_folder)))

    def test_no_wired_text_leads_to_the_source_of_a_document(self) -> None:
        result = self.wire([FLOWS_MODULE, NOTES_MODULE])
        for path in files_under(result.wired_folder):
            if path.endswith(".md"):
                self.assertNotIn(str(ORDER_FLOW), (result.wired_folder / path).read_text(encoding="utf-8"), path)

    def test_the_parts_of_the_orientation_report_list_the_flows_and_name_the_script_of_the_session_s_flow(self) -> None:
        result = self.wire([FLOWS_MODULE, READER_MODULE])
        self.assertEqual(result.issues.as_dicts(), [])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(handed["problems"], [])
        text_parts = [part for part in handed["parts"] if not is_script_part(part)]
        script_parts = [part for part in handed["parts"] if is_script_part(part)]
        self.assertEqual(len(text_parts), 1)
        self.assertNotIn("catering", text_parts[0]["text"])
        self.assertEqual([(part["module_folder"], part["script"]) for part in script_parts], [(str(MODULE_FOLDER), "current")])
        self.assertIn(script_parts[0]["script"], MODULE_JSON["scripts"])

    def test_the_flows_part_lists_each_routed_flow_with_its_skill_and_asks_nothing(self) -> None:
        result = self.wire([FLOWS_MODULE, READER_MODULE])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        [flows_part] = [part for part in handed["parts"] if not is_script_part(part)]
        description = read_document(ORDER_FLOW / "README.md")[0]["description"]
        skill = FLOW_SKILLS.flow_skill_name(ORDER_FLOW.name)
        self.assertEqual(flows_part["text"], FLOW_PARTS.FLOW_LIST_LINE.format(flow=ORDER_FLOW.name, description=description, skill=skill))

    def settings_of(self, result: WireProfileResult) -> dict:
        """Read the settings file that this module's folder of the wired folder holds."""
        return json.loads((result.wired_folder / read_places(result.wired_folder).wired_module_file(path_key(MODULE_FOLDER), "flows.json")).read_text(encoding="utf-8"))

    def test_a_default_flow_that_names_a_known_flow_is_kept_in_the_settings_file(self) -> None:
        result = self.wire([FLOWS_MODULE], {"default_flow": "order"})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(self.settings_of(result), {"default_flow": "order"})

    def test_a_default_flow_that_is_no_known_flow_takes_its_default_with_an_issue(self) -> None:
        for value in ("unknown", 5):
            with self.subTest(value=value):
                result = self.wire([FLOWS_MODULE], {"default_flow": value})
                self.assertEqual(self.settings_of(result), {"default_flow": ""})
                issues = [issue for issue in result.issues.as_dicts() if "default_flow" in issue["message"]]
                self.assertEqual(len(issues), 1)

    def test_an_amendment_of_each_text_of_a_flow_changes_that_text_and_no_other(self) -> None:
        plain, amended = self.wire([FLOWS_MODULE]), self.wire([FLOWS_MODULE, NOTES_MODULE])
        self.assertEqual(amended.issues.as_dicts(), [])
        slip = f"{amended.wired_folder}/{documents_of(amended)}/skills/take/slip.md"
        texts = {}
        for result in (plain, amended):
            texts[result.wired_folder] = {
                "README": wired_skill_text(result, "flow-order"),
                "take": wired_skill_text(result, "order-take"),
                **{name: (result.wired_folder / documents_of(result) / f"{name}.md").read_text(encoding="utf-8") for name in ("start", "end", "pricing-notes")},
            }
        for amendment in sorted(NOTES_AMENDMENTS.glob("*.md")):
            added = amendment_added_text(amendment).replace("`slip.md`", f"`{slip}`").replace("{{FILE:slip.md}}", slip)
            self.assertEqual([name for name, text in texts[amended.wired_folder].items() if added in text], [amendment.stem])
            self.assertNotIn(added, texts[plain.wired_folder][amendment.stem])

    def test_without_a_routed_flow_nothing_is_handed(self) -> None:
        result = self.wire([READER_MODULE])
        self.assertEqual(result.issues.as_dicts(), [])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(handed, {"parts": [], "problems": []})
        self.assertFalse(any("flow" in path for path in files_under(result.wired_folder) if path != PARTS_FILE))


if __name__ == "__main__":
    unittest.main()
