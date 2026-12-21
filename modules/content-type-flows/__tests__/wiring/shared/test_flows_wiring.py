"""Tests of wiring a temporary profile that loads content-type-flows, a fixture module with flows, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.issues.issues import Issues
from lib.forms.orientation_report_part import is_script_part
from lib.names.names import path_key
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
BRAND = stock_brand()
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring"
FLOWS_MODULE = FIXTURES / BRAND / "bakery-orders"
READER_MODULE = FIXTURES / "shared" / "report-reader"
MODULE_JSON = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))
DOCUMENTS = f"documents/{path_key(FLOWS_MODULE)}/flows/order"
PARTS_FILE = "report-parts.json"

# The parts of the orientation report that this module hands, which no module of the run reads without the reader.
PARTS_ISSUE = {"source": "handoff orientation_report_part", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}
# The part of the status line that this module hands, which no module of the run reads without a status line module.
STATUS_PART_ISSUE = {"source": "handoff status_line_part", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}
# The content of this module's amendment, which no module of the run applies without a module that handles amendments.
AMENDMENTS_ISSUE = {"source": "content-type amendments", "message": f"no loaded module handles it, so the content of {path_key(MODULE_FOLDER)} is ignored"}

# HELPERS ---------------------------------------------------------------- #


def handed_flows_file():
    """Import the file of this module's flows hand connector as the wiring loads it, so that its relative imports resolve."""
    wirings = load_wiring([SimpleNamespace(name=path_key(MODULE_FOLDER), folder=str(MODULE_FOLDER))], BRAND, Issues())
    [function] = [connector.function for connector in wirings[0].connectors[PHASE_HAND] if connector.function.__name__ == "hand_flows"]
    return importlib.import_module(function.__module__)


# VARIABLES ---------------------------------------------------------------- #

QUESTION_LINE = handed_flows_file().QUESTION_LINE

# CORE - TESTS ---------------------------------------------------------------- #


class FlowsWiringTest(unittest.TestCase):
    def wire(self, fixtures: List[Path], flows_options: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with this module, the given fixture modules, and the agent module installing no plugin, keeping the temporary engine root."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, settings=flows_options or {}),
            *(LoadedModule(fixture) for fixture in fixtures),
            LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}),
        ]
        wiring = wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules)
        self.engine = wiring.engine
        return wiring.result

    def written_text(self, result: WireProfileResult, name: str) -> str:
        """Give the text of the one written file of a procedure or a piece, found by its name as a folder or a file stem."""
        found = [path for path in files_under(result.wired_folder) if name in Path(path).parts or Path(path).stem == name]
        self.assertEqual(len(found), 1, name)
        return (result.wired_folder / found[0]).read_text(encoding="utf-8")

    def keep_command(self, result: WireProfileResult, flow: str) -> str:
        """Give the command that keeps a flow, as this module's procedures write it."""
        return run_line(str(self.engine), result.wired_folder, path_key(MODULE_FOLDER), "select", [flow])

    def test_a_flow_becomes_its_procedure_its_guides_and_its_documents_with_their_pointers_as_paths(self) -> None:
        result = self.wire([FLOWS_MODULE])
        self.assertCountEqual(result.issues.as_dicts(), [AMENDMENTS_ISSUE, PARTS_ISSUE, STATUS_PART_ISSUE])
        wired = result.wired_folder
        written = files_under(wired)
        for file in ("start.md", "end.md", "pricing-notes.md"):
            self.assertIn(f"{DOCUMENTS}/{file}", written)
        notes = f"{wired}/{DOCUMENTS}/pricing-notes.md"
        self.assertIn(f"`{notes}`", (wired / DOCUMENTS / "start.md").read_text(encoding="utf-8"))
        flow = self.written_text(result, "flow-order")
        for expected in (f"`{notes}`", f"]({notes}#bulk)", "`ledger.md`", f"{wired}/{DOCUMENTS}/start.md", f"{wired}/{DOCUMENTS}/end.md", self.keep_command(result, "order")):
            self.assertIn(expected, flow)
        take = self.written_text(result, "order:take")
        for expected in ("the customer's name", f"`{notes}`", self.keep_command(result, "order")):
            self.assertIn(expected, take)
        self.assertIn("allowed-tools", self.written_text(result, "order:bake"))
        self.written_text(result, "order:pack")
        self.assertFalse(any("sweep" in path or "catering" in path for path in written))

    def test_the_parts_of_the_orientation_report_list_the_flows_and_name_the_script_of_the_session_s_flow(self) -> None:
        result = self.wire([FLOWS_MODULE, READER_MODULE])
        self.assertCountEqual(result.issues.as_dicts(), [AMENDMENTS_ISSUE, STATUS_PART_ISSUE])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(handed["problems"], [])
        text_parts = [part for part in handed["parts"] if not is_script_part(part)]
        script_parts = [part for part in handed["parts"] if is_script_part(part)]
        self.assertEqual(len(text_parts), 1)
        self.assertIn("- order: Baking to order.", text_parts[0]["text"])
        self.assertIn(run_line(str(self.engine), result.wired_folder, path_key(MODULE_FOLDER), "select", ["--default"]), text_parts[0]["text"])
        self.assertNotIn("catering", text_parts[0]["text"])
        self.assertEqual([(part["module"], part["script"]) for part in script_parts], [(path_key(MODULE_FOLDER), "current")])
        self.assertIn(script_parts[0]["script"], MODULE_JSON["scripts"])

    def test_the_flows_part_carries_the_question_that_asks_which_flow_to_work_in_whenever_a_flow_is_routed(self) -> None:
        result = self.wire([FLOWS_MODULE, READER_MODULE])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        [flows_part] = [part for part in handed["parts"] if not is_script_part(part)]
        self.assertIn(QUESTION_LINE, flows_part["text"])

    def settings_of(self, result: WireProfileResult) -> dict:
        """Read the settings file that this module's folder of the wired folder holds."""
        return json.loads((result.wired_folder / path_key(MODULE_FOLDER) / "flows.json").read_text(encoding="utf-8"))

    def test_a_default_flow_that_names_a_known_flow_is_kept_in_the_settings_file(self) -> None:
        result = self.wire([FLOWS_MODULE], {"default_flow": "order"})
        self.assertCountEqual(result.issues.as_dicts(), [AMENDMENTS_ISSUE, PARTS_ISSUE, STATUS_PART_ISSUE])
        self.assertEqual(self.settings_of(result), {"default_flow": "order"})

    def test_a_default_flow_that_is_no_known_flow_is_reported_and_ignored(self) -> None:
        for value in ("unknown", 5):
            with self.subTest(value=value):
                result = self.wire([FLOWS_MODULE], {"default_flow": value})
                self.assertEqual(self.settings_of(result), {"default_flow": ""})
                issues = [issue for issue in result.issues.as_dicts() if "default_flow" in issue["message"]]
                self.assertEqual(len(issues), 1)

    def test_without_a_routed_flow_nothing_is_handed(self) -> None:
        result = self.wire([READER_MODULE])
        self.assertEqual(result.issues.as_dicts(), [AMENDMENTS_ISSUE])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(handed, {"parts": [], "problems": []})
        self.assertFalse(any("flow" in path for path in files_under(result.wired_folder) if path != PARTS_FILE))


if __name__ == "__main__":
    unittest.main()
