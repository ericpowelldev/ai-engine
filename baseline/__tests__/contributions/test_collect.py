"""Tests of collecting the always-on text, the content loaded on demand, and the handed procedures and pieces, and of running the content steps on the texts of contributions."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.content.entry import Entry
from baseline.content.gather import ContentType
from baseline.content.steps import STAGE_FILL, order_steps
from baseline.contributions.collect import (
    AlwaysOnPiece,
    OnDemandPiece,
    collect_on_demand,
    collect_procedures,
    join_always_on,
    on_demand_pieces,
    ordered_always_on,
    prepare_always_on,
    prepare_on_demand_pieces,
    prepare_procedures,
    read_always_on_piece,
    read_handed_contributions,
)
from baseline.contributions.procedures import Procedure
from baseline.issues.issues import Issues
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.procedure import PROCEDURE, build_procedure
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

FIRST_FOLDER = "/engine/modules/first"
ABSENT_FOLDER = "/engine/modules/absent"

# HELPERS ---------------------------------------------------------------- #


def content_type(name: str, on_demand: bool) -> ContentType:
    """Build a handled content-type with only what collecting reads."""
    return ContentType(name, "handler", Path("."), f"content/{name}", "v.py", on_demand)


def filling(text, facts, issues):
    """Fill the token `{{WHO}}` with the module and text type of the text."""
    return text.replace("{{WHO}}", f"{facts.module}:{facts.text_type}:{facts.context}")


# CORE - COLLECT TESTS ---------------------------------------------------------------- #


class AlwaysOnTest(unittest.TestCase):
    def test_pieces_join_by_place_then_load_order_with_empty_ones_left_out(self) -> None:
        pieces = [
            AlwaysOnPiece("one", "Late.\n", 20),
            AlwaysOnPiece("two", "  ", 5),
            AlwaysOnPiece("three", "First of ten.", 10),
            AlwaysOnPiece("four", "Second of ten.", 10),
        ]
        self.assertEqual(join_always_on(pieces), "First of ten.\n\nSecond of ten.\n\nLate.")
        self.assertEqual([piece.module for piece in ordered_always_on(pieces)], ["three", "four", "one"])
        self.assertEqual(join_always_on(pieces), "\n\n".join(piece.text for piece in ordered_always_on(pieces)))

    def test_a_handed_piece_needs_a_text_and_a_whole_number_and_may_state_a_content_type(self) -> None:
        issues = Issues()
        self.assertEqual(read_always_on_piece("one", {"text": "Hi.", "place": 3}, issues), AlwaysOnPiece("one", "Hi.", 3))
        self.assertEqual(read_always_on_piece("one", build_always_on_text("Hi.", 3, "notes"), issues).content_type, "notes")
        wrong = ({"text": "Hi."}, {"text": 1, "place": 3}, {"text": "Hi.", "place": True}, "Hi.", {"text": "Hi.", "place": 3, "content_type": "Two Words"})
        for handed in wrong:
            with self.subTest(handed=handed):
                self.assertIsNone(read_always_on_piece("one", handed, issues))
        self.assertEqual(len(issues), len(wrong))


class HandedContributionsTest(unittest.TestCase):
    def test_each_wrong_handed_value_is_one_issue_and_the_right_ones_are_kept(self) -> None:
        good_procedure = build_procedure("wrap", "Wrap up.", None, "Steps.", "the notes", {"brandx": {"model": "small"}})
        wrong_procedures = [
            build_procedure("wrap", "", None, "Steps."),
            build_procedure("wrap", "Wrap up.", "nobody", "Steps."),
            build_procedure("../wrap", "Wrap up.", None, "Steps."),
            build_procedure("wrap", "Wrap up.", None, "Steps.", input_hint="  "),
            dict(build_procedure("wrap", "Wrap up.", None, "Steps."), brand_keys={"brandx": "small"}),
            dict(build_procedure("wrap", "Wrap up.", None, "Steps."), brand_keys={"Brand X": {}}),
        ]
        good_piece = build_on_demand_piece("tidy", "notes", "Steps.", filetypes=["*.py"])
        wrong_pieces = [
            build_on_demand_piece("tidy", "notes", "  "),
            build_on_demand_piece("tidy", "Notes", "Steps."),
            build_on_demand_piece("tidy up", "notes", "Steps."),
            build_on_demand_piece("tidy", "notes", "Steps.", filetypes=["./*.py"]),
            dict(build_on_demand_piece("tidy", "notes", "Steps."), description=3),
            build_on_demand_piece("tidy", "notes", "Steps.", input_hint="  "),
            dict(build_on_demand_piece("tidy", "notes", "Steps."), brand_keys={"brandx": "small"}),
            build_on_demand_piece("tidy", "notes", "Steps.", module_folder="  "),
        ]
        handed = {
            PROCEDURE: [(value, "one") for value in [good_procedure] + wrong_procedures],
            ON_DEMAND_PIECE: [(value, "two") for value in [good_piece] + wrong_pieces],
            ALWAYS_ON_TEXT: [(build_always_on_text("Hi.", 1), "three"), ({"text": "Hi."}, "three")],
        }
        issues = Issues()
        collected = read_handed_contributions(handed, ["one", "two", "three"], issues)
        self.assertEqual(len(issues), len(wrong_procedures) + len(wrong_pieces) + 1)
        procedure = collected.procedures[0]
        self.assertEqual(
            (len(collected.procedures), procedure.module, procedure.input, procedure.brand_keys),
            (1, "one", "the notes", {"brandx": {"model": "small"}}),
        )
        self.assertEqual(collected.on_demand, (OnDemandPiece("tidy", "notes", "two", "", "Steps.", ("*.py",)),))
        self.assertEqual(collected.always_on, (AlwaysOnPiece("three", "Hi.", 1),))

    def test_a_handed_text_is_the_item_of_the_module_that_brought_it_and_a_piece_keeps_its_input_and_brand_keys(self) -> None:
        keys = {"brandx": {"model": "small"}}
        handed = {
            PROCEDURE: [(build_procedure("wrap", "Wrap up.", None, "Steps.", module_folder=FIRST_FOLDER), "handler"), (build_procedure("tidy", "Tidy.", None, "Steps."), "handler")],
            ON_DEMAND_PIECE: [(build_on_demand_piece("proof", "notes", "Steps.", input_hint="the dough", brand_keys=keys, module_folder=FIRST_FOLDER), "handler")],
            ALWAYS_ON_TEXT: [(build_always_on_text("Hi.", 1, module_folder=FIRST_FOLDER), "handler"), (build_always_on_text("Lost.", 1, module_folder=ABSENT_FOLDER), "handler")],
        }
        issues = Issues()
        first = path_key(FIRST_FOLDER)
        collected = read_handed_contributions(handed, [first, "handler"], issues)
        self.assertEqual([(item.name, item.module) for item in collected.procedures], [("wrap", first), ("tidy", "handler")])
        piece = collected.on_demand[0]
        self.assertEqual((piece.module, piece.input, piece.brand_keys), (first, "the dough", keys))
        self.assertEqual(collected.always_on, (AlwaysOnPiece(first, "Hi.", 1),))
        self.assertEqual([(issue.source, ABSENT_FOLDER in issue.message) for issue in issues], [("module handler", True)])

    def test_a_later_module_wins_by_name_whether_it_hands_or_gathers(self) -> None:
        order = ["first", "second", "third"]
        gathered = {
            "wrap": Procedure("wrap", "second", "Gathered.", None, "Body."),
            "tidy": Procedure("tidy", "second", "Gathered.", None, "Body."),
        }
        handed = [
            Procedure("wrap", "first", "Handed early.", None, "Body."),
            Procedure("tidy", "third", "Handed late.", None, "Body."),
            Procedure("open", "first", "Handed only.", None, "Body."),
        ]
        collected = collect_procedures(gathered, handed, order)
        self.assertEqual(list(collected), ["wrap", "tidy", "open"])
        self.assertEqual([collected[name].module for name in collected], ["second", "third", "first"])

    def test_pieces_are_one_per_content_type_and_name_a_later_module_winning(self) -> None:
        order = ["first", "second"]
        gathered = [OnDemandPiece("tidy", "notes", "first", "", "Gathered.", ()), OnDemandPiece("tidy", "guides", "first", "", "Other type.", ())]
        handed = [OnDemandPiece("tidy", "notes", "second", "", "Handed.", ())]
        collected = collect_on_demand(gathered, handed, order)
        self.assertEqual([(piece.content_type, piece.body) for piece in collected], [("guides", "Other type."), ("notes", "Handed.")])

    def test_each_procedure_and_piece_that_loses_is_kept_in_replaced(self) -> None:
        order = ["first", "second", "third"]
        gathered = {
            "wrap": Procedure("wrap", "second", "Gathered.", None, "Body."),
            "tidy": Procedure("tidy", "second", "Gathered.", None, "Body."),
        }
        handed = [
            Procedure("wrap", "first", "Handed early.", None, "Body."),
            Procedure("tidy", "third", "Handed late.", None, "Body."),
            Procedure("open", "first", "Handed only.", None, "Body."),
        ]
        replaced = []
        collect_procedures(gathered, handed, order, replaced)
        self.assertEqual(replaced, [handed[0], gathered["tidy"]])
        piece_order = ["first", "second"]
        gathered_pieces = [OnDemandPiece("tidy", "notes", "first", "", "Gathered.", ()), OnDemandPiece("tidy", "guides", "first", "", "Other type.", ())]
        handed_pieces = [OnDemandPiece("tidy", "notes", "second", "", "Handed.", ())]
        replaced_pieces = []
        collect_on_demand(gathered_pieces, handed_pieces, piece_order, replaced_pieces)
        self.assertEqual(replaced_pieces, [gathered_pieces[0]])


class OnDemandTest(unittest.TestCase):
    def test_only_types_whose_handler_declares_on_demand_give_pieces(self) -> None:
        types = {"guides": content_type("guides", True), "notes": content_type("notes", False)}
        content = {
            "guides": [
                Entry("tidy", "one", {"description": "Tidy up.", "body": "Steps.", "filetypes": ["**/*.py"]}),
                Entry("plain", "two", {"body": "Only a body."}),
                Entry("hollow", "two", {"description": "No body."}),
            ],
            "notes": [Entry("note", "one", {"body": "Never on demand."})],
            "unhandled": [Entry("stray", "one", {"body": "No handler."})],
        }
        issues = Issues()
        pieces = on_demand_pieces(types, content, issues)
        self.assertEqual([piece.name for piece in pieces], ["tidy", "plain"])
        self.assertEqual(pieces[0].filetypes, ("**/*.py",))
        self.assertEqual((pieces[1].description, pieces[1].filetypes), ("", ()))
        self.assertEqual([issue.source for issue in issues], ["module two guides/hollow"])


class PrepareTest(unittest.TestCase):
    def test_the_steps_run_on_procedures_the_always_on_pieces_and_the_handed_pieces(self) -> None:
        steps = order_steps([("brandx-module", STAGE_FILL, filling)], Issues())
        procedures = {"wrap": Procedure("wrap", "one", "By {{WHO}}.", "both", "Body by {{WHO}}.")}
        prepared = prepare_procedures(procedures, steps, "ctx", {}, Issues())
        self.assertEqual(prepared["wrap"].description, "By one:procedures:ctx.")
        self.assertEqual(prepared["wrap"].body, "Body by one:procedures:ctx.")
        self.assertEqual(procedures["wrap"].body, "Body by {{WHO}}.")
        pieces = prepare_always_on([AlwaysOnPiece("two", "{{WHO}}", 1, "notes")], steps, "ctx", {}, Issues())
        self.assertEqual(pieces, [AlwaysOnPiece("two", "two:always_on:ctx", 1, "notes")])
        handed = prepare_on_demand_pieces([OnDemandPiece("tidy", "notes", "three", "By {{WHO}}.", "Body by {{WHO}}.", ())], steps, "ctx", {}, Issues())
        self.assertEqual((handed[0].description, handed[0].body), ("By three:notes:ctx.", "Body by three:notes:ctx."))

    def test_each_prepared_text_sees_the_settings_of_its_own_module(self) -> None:
        def labelling(text, facts, issues):
            """Fill the token `{{LABEL}}` with the label of the text's own module."""
            return text.replace("{{LABEL}}", str(facts.settings.get("label")))

        steps = order_steps([("brandx-module", STAGE_FILL, labelling)], Issues())
        settings = {"one": {"label": "first"}, "two": {"label": "second"}}
        prepared = prepare_procedures({"wrap": Procedure("wrap", "one", "{{LABEL}}", None, "{{LABEL}}")}, steps, "ctx", settings, Issues())
        pieces = prepare_always_on([AlwaysOnPiece("two", "{{LABEL}}", 1, "notes")], steps, "ctx", settings, Issues())
        self.assertEqual(prepared["wrap"].body, settings["one"]["label"])
        self.assertEqual(pieces[0].text, settings["two"]["label"])

    def test_a_procedure_s_texts_are_named_by_its_text_name_when_it_states_one(self) -> None:
        steps = order_steps([("one", STAGE_FILL, lambda text, facts, issues: f"{text}@{facts.name}")], Issues())
        procedures = {
            "flow-order": Procedure("flow-order", "one", "D", None, "B", text_name="order--README"),
            "tidy": Procedure("tidy", "one", "D", None, "B"),
        }
        prepared = prepare_procedures(procedures, steps, "ctx", {}, Issues())
        self.assertEqual((prepared["flow-order"].description, prepared["flow-order"].body), ("D@order--README", "B@order--README"))
        self.assertEqual(prepared["tidy"].body, "B@tidy")


if __name__ == "__main__":
    unittest.main()
