"""Tests of the routed content in the hand phase and of the contributions that modules hand: procedures, pieces loaded on demand, and pieces of the always-on text, each collected with the gathered ones and run through the content steps once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json, write_stock_profile
from baseline.connectors.session_context import Handoffs
from baseline.connectors.wire_profile import WireProfileResult, check_named_procedures, report_late_handed, wire_profile
from baseline.content.entry import Entry
from baseline.contributions.collect import AlwaysOnPiece, HandedContributions, OnDemandPiece
from baseline.contributions.procedures import Procedure
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, PROFILE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.wired_folder.location import wired_folder_of
from lib.forms.procedure import PROCEDURE
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
FIXTURES = Path(__file__).resolve().parents[2] / "__fixtures__" / "connectors"
ONCE = "<once>!"

# CORE - HANDED CONTRIBUTIONS TESTS ---------------------------------------------------------------- #


class HandedContributionsWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls._temp = temp
        root = Path(os.path.abspath(temp.name))
        home = root / "home"
        home.mkdir()
        engine = root / "engine"
        shutil.copytree(FIXTURES / "wire_profile", engine / "modules", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(FIXTURES / "handed_contributions" / "pantry", engine / "modules" / "pantry", ignore=shutil.ignore_patterns("__pycache__"))
        write_json(engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
        stock = write_stock_profile(engine, ["../../modules/brand-writer"])
        profile = root / "profiles" / "bakery"
        write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", "brands": [BRAND]})
        modules = [{"path": f"../../engine/modules/{name}"} for name in ("kitchen", "pantry")]
        write_json(profile / LOAD_ORDER_FILE_NAME, {"modules": modules})
        cls.result: WireProfileResult = wire_profile(
            str(profile), BRAND, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform="linux", environ={}
        )
        cls.pantry_key = path_key(engine / "modules" / "pantry")
        cls.kitchen_key = path_key(engine / "modules" / "kitchen")
        folder = wired_folder_of(profile, BRAND)
        cls.seen = json.loads((folder / "seen.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def test_the_wiring_has_no_issue(self) -> None:
        self.assertEqual([(issue.source, issue.message) for issue in self.result.issues], [])

    def test_a_procedure_built_from_the_routed_content_in_the_hand_phase_goes_through_the_steps_once(self) -> None:
        module, _description, body, input_hint, brand_keys = self.seen["procedures"]["bake-bread"]
        self.assertEqual(module, self.pantry_key)
        self.assertIn("the corner shop", body)
        self.assertIn("/close-till", body)
        self.assertNotIn("{{", body)
        self.assertEqual(body.count(ONCE), 1)
        self.assertNotIn(ONCE + "!", body)
        self.assertEqual((input_hint, brand_keys), ("the loaf", {BRAND: {"model": "small"}}))

    def test_a_handed_procedure_of_a_later_module_wins_over_a_gathered_one(self) -> None:
        module, description, _body, input_hint, brand_keys = self.seen["procedures"]["close-till"]
        self.assertEqual((module, input_hint, brand_keys), (self.pantry_key, None, {}))
        self.assertEqual(description, "Close the till of the corner shop " + ONCE)

    def test_a_handed_piece_loaded_on_demand_joins_the_gathered_ones_through_the_steps_once(self) -> None:
        pieces = {(content_type, name): rest for content_type, name, *rest in self.seen["on_demand"]}
        self.assertEqual(sorted(pieces), [("notes", "bread"), ("notes", "proofing")])
        self.assertEqual(pieces[("notes", "proofing")], [self.pantry_key, "How dough is proofed.", "Proof in the corner shop " + ONCE])

    def test_the_always_on_pieces_come_in_order_with_their_module_and_content_type_beside_the_joined_text(self) -> None:
        pieces = self.seen["always_on_pieces"]
        self.assertEqual([(module, content_type) for module, content_type, _text in pieces], [(self.pantry_key, "notes"), (self.kitchen_key, None)])
        self.assertEqual(pieces[0][2], "Pantry first. " + ONCE)
        self.assertEqual(self.seen["always_on"], "\n\n".join(text for _module, _type, text in pieces))


class LateAndNamedTest(unittest.TestCase):
    def test_a_form_handed_after_the_hand_phase_is_one_warning_per_module(self) -> None:
        handoffs = Handoffs()
        handoffs.hand(PROCEDURE, {"name": "early"}, "one")
        collected = {PROCEDURE: handoffs.get_with_modules(PROCEDURE)}
        handoffs.hand(PROCEDURE, {"name": "late"}, "two")
        handoffs.hand(PROCEDURE, {"name": "later"}, "two")
        issues = Issues()
        report_late_handed(handoffs, collected, issues)
        self.assertEqual([issue.source for issue in issues], ["module two"])

    def test_the_check_of_named_procedures_covers_handed_procedures_and_pieces(self) -> None:
        procedures = {"wrap": Procedure("wrap", "one", "Wrap.", None, "Then {{PROCEDURE:gone}}.")}
        handed = HandedContributions(
            procedures=(),
            on_demand=(OnDemandPiece("tidy", "notes", "two", "", "Run {{PROCEDURE:wrap}} and {{PROCEDURE:lost}}.", ()),),
            always_on=(AlwaysOnPiece("three", "See {{PROCEDURE:missing}}.", 1),),
        )
        content = {"notes": [Entry("bread", "four", {"body": "{{PROCEDURE:wrap}}"})]}
        issues = Issues()
        check_named_procedures(procedures, handed, content, issues)
        self.assertEqual(
            sorted(issue.source for issue in issues),
            ["module one procedures/wrap", "module three always-on text", "module two notes/tidy"],
        )


if __name__ == "__main__":
    unittest.main()
