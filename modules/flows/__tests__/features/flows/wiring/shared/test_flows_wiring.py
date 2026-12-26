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
from baseline.features.content.entry import Entry
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import read_places
from baseline.features.wired_folder.writer import PART_BODY
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.documents.copies import DocumentCopy
from lib.forms.orientation_report_part import is_script_part
from lib.forms.starting_flow import STARTING_FLOW, build_starting_flow
from lib.names.names import path_key
from lib.runs.runs import run_line
from lib.sessions.flow import DEFAULT_FLOW, FLOWS_CONTENT_TYPE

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
VALIDATE = import_module_file(MODULE_FOLDER / "features" / "flows" / "validate.py")

# HELPERS ---------------------------------------------------------------- #


def documents_of(result: WireProfileResult) -> str:
    """Give the place of the copies of the fixture flow's documents in the wired folder."""
    return f"{read_places(result.wired_folder).wired_documents_folder(path_key(FLOWS_MODULE))}/flows/order"


# CORE - TESTS ---------------------------------------------------------------- #


class DocumentLoadTest(unittest.TestCase):
    def test_every_document_of_a_flow_is_measured_as_a_body_of_its_module(self) -> None:
        for name in ("start", "end", "pricing-notes"):
            load = FLOW_FILES.document_load(SimpleNamespace(module="bakery", folder="order"), DocumentCopy(f"{name}.md", f"{name}.md", "\n Text of a document. \n"))
            self.assertEqual((load.part, load.module, load.text), (PART_BODY, "bakery", "Text of a document."))

    def test_only_the_start_and_end_documents_of_the_flow_itself_state_a_kind(self) -> None:
        entry = SimpleNamespace(module="bakery", folder="order")
        step = os.path.join(entry.folder, "skills", "take")
        cases = ((entry.folder, "start", FLOW_SKILLS.START_KIND), (entry.folder, "end", FLOW_SKILLS.END_KIND), (entry.folder, "pricing-notes", ""), (step, "start", ""), (step, "slip", ""))
        for folder, name, kind in cases:
            with self.subTest(folder=folder, name=name):
                source = os.path.join(folder, f"{name}.md")
                self.assertEqual(FLOW_FILES.document_load(entry, DocumentCopy(source, source, "Text.")).kind, kind)

    def test_the_load_of_an_amended_start_text_carries_its_added_characters(self) -> None:
        entry = SimpleNamespace(module="bakery", folder="order")
        source = os.path.join(entry.folder, "start.md")
        load = FLOW_FILES.document_load(entry, DocumentCopy(source, source, "Text.\n\nMore.", added_chars=7))
        self.assertEqual((load.kind, load.added_chars), (FLOW_SKILLS.START_KIND, 7))


class SkillKindTest(unittest.TestCase):
    def test_the_skill_of_a_flow_and_each_of_its_skills_state_their_kind(self) -> None:
        [fields], _problems = VALIDATE.validate(ORDER_FLOW, {})
        entry = Entry(fields["name"], "bakery", fields["fields"], str(ORDER_FLOW))
        context = SimpleNamespace(
            brand=BRAND,
            platform="linux",
            module_folder=str(MODULE_FOLDER),
            places=SimpleNamespace(engine_root="engine", module_folders={"bakery": str(FLOWS_MODULE)}),
            writer=SimpleNamespace(wired_folder=Path("wired")),
        )
        self.assertEqual(FLOW_SKILLS.flow_skill(context, entry)["kind"], FLOW_SKILLS.MAIN_KIND)
        steps = FLOW_SKILLS.skills_of_flow(context, entry)
        self.assertEqual({skill["kind"] for skill in steps}, {FLOW_SKILLS.STEP_KIND})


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
        copies = f"{result.wired_folder}{os.sep}{documents_of(result)}"
        notes, slip = f"{copies}/pricing-notes.md", f"{copies}/skills/take/slip.md"
        flow = wired_skill_text(result, "flow-order")
        for expected in (f"`{notes}`", f"]({notes}#bulk)", "`ledger.md`", f"`{copies}/start.md`", f"`{copies}/end.md`", self.keep_command(result, "order")):
            self.assertIn(expected, flow)
        self.assertTrue(flow.rstrip().endswith(FLOW_SKILLS.WINS_LINE))
        take = wired_skill_text(result, "order-take")
        for expected in ("the customer's name", f"`{notes}`", f"has {notes} too", f"`{slip}`", self.keep_command(result, "order")):
            self.assertIn(expected, take)
        self.assertIn(f"see {notes}, then", Path(copies, "start.md").read_text(encoding="utf-8"))
        self.assertIn(f"`{notes}`", Path(slip).read_text(encoding="utf-8"))
        self.assertIn("allowed-tools", wired_skill_text(result, "order-bake"))
        wired_skill_text(result, "order-pack")
        self.assertFalse(any("sweep" in path or "catering" in path for path in files_under(result.wired_folder)))

    def test_a_routed_flow_brings_the_skill_of_default_which_keeps_it_and_wins_over_nothing(self) -> None:
        result = self.wire([FLOWS_MODULE])
        text = wired_skill_text(result, FLOW_SKILLS.flow_skill_name(DEFAULT_FLOW))
        for expected in (FLOW_SKILLS.DEFAULT_FLOW_DESCRIPTION, FLOW_SKILLS.DEFAULT_FLOW_TEXT, self.keep_command(result, DEFAULT_FLOW)):
            self.assertIn(expected, text)
        self.assertNotIn(FLOW_SKILLS.WINS_LINE, text)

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

    def test_the_flows_part_names_each_routed_flow_and_the_form_of_its_skill(self) -> None:
        result = self.wire([FLOWS_MODULE, READER_MODULE])
        handed = json.loads((result.wired_folder / PARTS_FILE).read_text(encoding="utf-8"))
        [flows_part] = [part for part in handed["parts"] if not is_script_part(part)]
        self.assertEqual(flows_part["text"], FLOW_PARTS.FLOW_LIST_LINE.format(flows=ORDER_FLOW.name, skill=FLOW_SKILLS.flow_skill_name("<name>"), default_skill=FLOW_SKILLS.flow_skill_name(DEFAULT_FLOW)))
        self.assertIn(f"`{FLOW_SKILLS.flow_skill_name(DEFAULT_FLOW)}`", flows_part["text"])

    def test_the_flows_part_names_several_flows_in_one_line_in_name_order(self) -> None:
        handed = []
        entries = [Entry(name, "bakery", {}, str(ORDER_FLOW)) for name in ("stock", "bake")]
        context = SimpleNamespace(texts=SimpleNamespace(content={FLOWS_CONTENT_TYPE: entries}), module_folder=str(MODULE_FOLDER), handoffs=SimpleNamespace(hand=lambda name, value: handed.append(value)))
        FLOW_PARTS.hand_orientation_parts(context)
        [text] = [part["text"] for part in handed if not is_script_part(part)]
        self.assertEqual(text, FLOW_PARTS.FLOW_LIST_LINE.format(flows="bake, stock", skill=FLOW_SKILLS.flow_skill_name("<name>"), default_skill=FLOW_SKILLS.flow_skill_name(DEFAULT_FLOW)))

    def test_the_status_line_part_runs_current_for_the_status_line(self) -> None:
        handed = []
        context = SimpleNamespace(
            content={FLOWS_CONTENT_TYPE: [Entry("bake", "bakery", {}, str(ORDER_FLOW))]},
            places=SimpleNamespace(engine_root="engine"),
            writer=SimpleNamespace(wired_folder=Path("wired")),
            module_folder=str(MODULE_FOLDER),
            handoffs=SimpleNamespace(hand=lambda name, value: handed.append(value)),
        )
        FLOW_PARTS.hand_status_line_part(context)
        [part] = handed
        self.assertEqual(part["command"], run_line("engine", Path("wired"), str(MODULE_FOLDER), "current", [FLOW_PARTS.STATUS_LINE_OPTION]))

    def settings_of(self, result: WireProfileResult) -> dict:
        """Read the settings file that this module's folder of the wired folder holds."""
        return json.loads((result.wired_folder / read_places(result.wired_folder).wired_module_file(path_key(MODULE_FOLDER), "flows.json")).read_text(encoding="utf-8"))

    def test_a_starting_flow_that_names_a_known_flow_is_kept_in_the_settings_file(self) -> None:
        result = self.wire([FLOWS_MODULE], {"starting_flow": "order"})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(self.settings_of(result), {"starting_flow": "order", "flows": ["order"]})

    def starting_flow_issues(self, result: WireProfileResult) -> list:
        """Give the wiring issues that name the option `starting_flow`."""
        return [issue for issue in result.issues.as_dicts() if "starting_flow" in issue["message"]]

    def test_default_is_the_option_s_value_and_is_accepted_when_set(self) -> None:
        for options in (None, {"starting_flow": DEFAULT_FLOW}):
            with self.subTest(options=options):
                result = self.wire([FLOWS_MODULE], options)
                self.assertEqual(result.issues.as_dicts(), [])
                self.assertEqual(self.settings_of(result)["starting_flow"], DEFAULT_FLOW)

    def test_a_starting_flow_that_is_blank_or_no_known_flow_becomes_default_with_an_issue(self) -> None:
        for value in ("  ", "unknown", 5):
            with self.subTest(value=value):
                result = self.wire([FLOWS_MODULE], {"starting_flow": value})
                self.assertEqual(self.settings_of(result)["starting_flow"], DEFAULT_FLOW)
                self.assertEqual(len(self.starting_flow_issues(result)), 1)

    def test_the_starting_flow_is_handed_checked_and_only_while_a_flow_is_routed(self) -> None:
        order = [Entry("order", "bakery", {}, str(ORDER_FLOW))]
        for value, entries, expected in (("order", order, ["order"]), ("unknown", order, [DEFAULT_FLOW]), ("order", [], [])):
            with self.subTest(value=value, entries=len(entries)):
                handed = []
                context = SimpleNamespace(
                    content={FLOWS_CONTENT_TYPE: entries},
                    options={"starting_flow": value},
                    option_defaults={"starting_flow": DEFAULT_FLOW},
                    handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))),
                )
                FLOW_FILES.hand_starting_flow(context)
                self.assertEqual(handed, [(STARTING_FLOW, build_starting_flow(flow)) for flow in expected])

    def test_an_unrouted_starting_flow_is_an_issue_even_with_no_routed_flow(self) -> None:
        self.assertEqual(len(self.starting_flow_issues(self.wire([READER_MODULE], {"starting_flow": "order"}))), 1)

    def test_an_amendment_of_each_text_of_a_flow_changes_that_text_and_no_other(self) -> None:
        plain, amended = self.wire([FLOWS_MODULE]), self.wire([FLOWS_MODULE, NOTES_MODULE])
        self.assertEqual(amended.issues.as_dicts(), [])
        slip = f"{amended.wired_folder}{os.sep}{documents_of(amended)}/skills/take/slip.md"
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
