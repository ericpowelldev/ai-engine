"""Tests of the checks of a reader's ledger, of its planted pieces, and of a second reader's answers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

ledgers = import_module_file(EVIDENCE_FOLDER / "ledgers.py")
pieces_rules = import_module_file(EVIDENCE_FOLDER / "pieces.py")

# CONSTANTS ---------------------------------------------------------------- #

GUIDE = "# The till\n\nCount the till at opening.\nCompare it with\nthe day's sales.\npass\n"
SHOWN = "Compare it with\nthe day's sales.\n"
JOINED = "--- code.py, lines 4 to 5 ---\ndef count():\n    ...\n\n--- guide.md, lines 1 to 3 ---\n(as in piece 1)\n"

# The characters of a stretch that a mark closes.
MARK = 200

# HELPERS ---------------------------------------------------------------- #


def place(path: str, first: int, last: int) -> Dict[str, Any]:
    """Give a place as an inventory holds it."""
    return {"path": path, "first_line": first, "last_line": last}


def one_break(piece: Any = 1, quote: Any = "Compare it with the day's sales.", reason: Any = "It names no time.") -> dict:
    """Give a break as a ledger states it."""
    return {"piece": piece, "quote": quote, "reason": reason}


# CORE - LEDGER TESTS ---------------------------------------------------------------- #


class LedgerTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        (self.folder / "guide.md").write_text(GUIDE, encoding="utf-8")
        (self.folder / "code.py").write_text("import os\n\n\ndef count():\n    return os.listdir()\n", encoding="utf-8")
        self.pack = {
            "id": "jars-1",
            "items": [{"id": f"shop:{name}", "name": name, "question": "Is it?", "evidence": "The line"} for name in ("clear", "timed")],
            "pieces": [
                {"id": 1, "hash": "a", "text": SHOWN, **place("guide.md", 4, 5), "places": [place("guide.md", 4, 5)]},
                {"id": 2, "hash": "b", "text": JOINED, **place("code.py", 4, 5), "places": [place("code.py", 4, 5), place("guide.md", 1, 3)]},
                {"id": 3, "hash": "c", "text": "def pour():\n    pass\n", **place("gone.py", 7, 8), "places": [place("gone.py", 7, 8)]},
            ],
        }
        self.marks = {str(piece["id"]): " ".join(pieces_rules.piece_marks(piece, MARK)) for piece in self.pack["pieces"]}

    def problems(self, *breaks: dict, pieces: Any = None, questions: Any = None) -> List[str]:
        """Check a ledger with some breaks of the first question, or with other pieces or questions."""
        ledger = {"pieces": self.marks if pieces is None else pieces, "questions": {"1": list(breaks), "2": []} if questions is None else questions}
        return ledgers.ledger_problems(self.pack, ledger, [str(self.folder)], MARK)

    def test_a_ledger_with_every_piece_and_question_has_no_problem_with_breaks_or_without(self) -> None:
        self.assertEqual(self.problems(), [])
        self.assertEqual(self.problems(one_break(), one_break("2", "def count():")), [])

    def test_a_piece_or_a_question_that_is_missing_or_unknown_is_a_problem(self) -> None:
        less = {number: marks for number, marks in self.marks.items() if number != "2"}
        for case, stated in (
            ("piece 2 is missing", {"pieces": less}),
            ("piece 9 is not in the pack", {"pieces": {**self.marks, "9": "ab12"}}),
            ("question 2 is missing", {"questions": {"1": []}}),
            ("question 3 is not in the pack", {"questions": {"1": [], "2": [], "3": []}}),
            ("question 1 has no list of breaks", {"questions": {"1": "none", "2": []}}),
            ("the ledger has no object pieces", {"pieces": [1, 2, 3]}),
            ("the ledger has no object questions", {"questions": []}),
        ):
            with self.subTest(case=case):
                self.assertEqual(self.problems(**stated), [case])

    def test_a_ledger_written_without_reading_lacks_the_marks(self) -> None:
        for marks in ("holds", "", self.marks["1"]):
            with self.subTest(marks=marks):
                self.assertGreaterEqual(len(self.problems(pieces={number: marks for number in self.marks})), 2)

    def test_a_quote_comes_from_the_piece_or_from_the_lines_of_its_places_and_from_nowhere_else(self) -> None:
        for quote, piece, is_right in (
            ("Compare   it with the\nday's sales.", 1, True),
            ("Count the till at opening.", 1, False),
            ("Count the till at opening.", 2, True),
            ("return os.listdir()", 2, True),
            ("Compare it with the day's sales.", 2, False),
            ("lines 1 to 3 ---", 2, False),
            ("(as in piece 1)", 2, False),
            ("Invented text of nobody.", 1, False),
        ):
            with self.subTest(quote=quote, piece=piece):
                self.assertEqual(self.problems(one_break(piece, quote)) == [], is_right)

    def test_a_quote_of_a_few_characters_has_to_be_a_whole_line(self) -> None:
        self.assertEqual(self.problems(one_break(3, "pass")), [])
        for piece, quote in ((1, "sales"), (2, "...")):
            with self.subTest(quote=quote):
                self.assertIn("too little", self.problems(one_break(piece, quote))[0])

    def test_a_break_without_a_quote_a_reason_or_a_piece_is_a_problem(self) -> None:
        for one in (one_break(quote=""), one_break(quote=None), one_break(reason=" "), one_break(reason="It breaks."), one_break(reason=one_break()["quote"]), one_break(piece=8), one_break(piece=None), "text"):
            with self.subTest(one=one):
                self.assertEqual(len(self.problems(one)), 1)

    def test_a_break_stated_twice_counts_once(self) -> None:
        ledger = {"pieces": self.marks, "questions": {"1": [one_break(), one_break("1", "Compare it  with the day's sales.")], "2": [one_break()]}}
        self.assertEqual([(one.piece, one.question) for one in ledgers.breaks_of(ledger)], [(1, 1), (1, 2)])

    def test_a_quote_is_found_at_its_line(self) -> None:
        first, second = self.pack["pieces"][:2]
        roots = [str(self.folder)]
        self.assertEqual(ledgers.place_of_quote(first, "the day's sales.", roots), ("guide.md", 5))
        self.assertEqual(ledgers.place_of_quote(second, "Count the till", roots), ("guide.md", 3))
        self.assertEqual(ledgers.place_of_quote(second, "def count(): ...", roots), ("code.py", 4))

    def test_a_file_that_is_no_object_or_names_a_thing_twice_cannot_be_read(self) -> None:
        file = self.folder / "jars-1.json"
        for text in ("{", "[]", '{"questions": {"1": [], "1": []}}'):
            with self.subTest(text=text):
                file.write_text(text, encoding="utf-8")
                value, problem = ledgers.read_answers(file)
                self.assertIsNone(value)
                self.assertIn(file.name, problem)
        file.write_text(json.dumps({"questions": {}}), encoding="utf-8")
        self.assertEqual(ledgers.read_answers(file), ({"questions": {}}, ""))


# CORE - PLANTED PIECE TESTS ---------------------------------------------------------------- #


class PlantedPieceTest(unittest.TestCase):
    def test_only_a_break_where_one_is_planted_and_none_where_none_is_judges_right(self) -> None:
        expected = {4: {1: True}, 7: {1: False}, 9: {2: True}}
        right = [ledgers.Break(4, 1, "q", "r"), ledgers.Break(9, 2, "q", "r")]
        for case, breaks, wrong in (
            ("right", right, []),
            ("right, with breaks of other questions and pieces", [*right, ledgers.Break(7, 2, "q", "r"), ledgers.Break(1, 1, "q", "r")], []),
            ("one missed", right[:1], [2]),
            ("only holds", [], [1, 2]),
            ("all flagged", [ledgers.Break(piece, question, "q", "r") for piece in expected for question in (1, 2)], [1]),
        ):
            with self.subTest(case=case):
                self.assertEqual(ledgers.misjudged_questions(expected, breaks), wrong)


# CORE - SECOND READER TESTS ---------------------------------------------------------------- #


class SecondReaderTest(unittest.TestCase):
    def setUp(self) -> None:
        found = [ledgers.Break(1, 1, "the first line", "It names no time."), ledgers.Break(2, 1, "the second line", "It names no place.")]
        self.breaks = {ledgers.break_id("jars-1", one): one for one in found}
        self.first, self.second = self.breaks

    def test_each_usable_answer_is_kept_and_what_settles_nothing_is_a_problem(self) -> None:
        good = {"verdict": ledgers.KEPT, "reason": "No line gives a time."}
        cases = (
            ({"verdict": ledgers.DROPPED, "reason": "The line above names it."}, True),
            ({"verdict": "maybe", "reason": "The line above names it."}, False),
            ({"verdict": ledgers.DROPPED}, False),
            ({"verdict": ledgers.DROPPED, "reason": "It names  no place."}, False),
            ({"verdict": ledgers.DROPPED, "reason": "Wrong."}, False),
            ("dropped", False),
        )
        for answer, is_usable in cases:
            with self.subTest(answer=answer):
                usable, problems = ledgers.usable_answers(self.breaks, {self.first: good, self.second: answer})
                self.assertEqual((set(usable), len(problems)), ({self.first, self.second} if is_usable else {self.first}, int(not is_usable)))

    def test_one_reason_for_every_break_and_an_unknown_break_settle_nothing(self) -> None:
        same = {"verdict": ledgers.KEPT, "reason": "This is a real break."}
        usable, problems = ledgers.usable_answers(self.breaks, {self.first: same, self.second: dict(same), "jars-1/none": {**same, "reason": "Another reason for it."}})
        self.assertEqual((usable, len(problems)), ({}, 3))

    def test_the_id_of_a_break_follows_its_pack_piece_question_and_quote(self) -> None:
        one = ledgers.Break(1, 1, "the first line", "It names no time.")
        ids = {ledgers.break_id(pack, other) for pack in ("jars-1", "jars-2") for other in (one, ledgers.Break(2, 1, one.quote, one.reason), ledgers.Break(1, 2, one.quote, one.reason), ledgers.Break(1, 1, "the last line", one.reason))}
        self.assertEqual(len(ids), 8)
        self.assertEqual(ledgers.break_id("jars-1", one), ledgers.break_id("jars-1", ledgers.Break(1, 1, "the  first line", "Another reason.")))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
