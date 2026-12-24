"""Tests of the pieces of evidence: their hash, their text, the split into packs, and the text of a pack."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

pieces_rules = import_module_file(EVIDENCE_FOLDER / "pieces.py")

# CONSTANTS ---------------------------------------------------------------- #

# The characters of a stretch that a mark closes.
MARK = 200

# HELPERS ---------------------------------------------------------------- #


def piece(text: str, line: int = 1, path: str = "jam/boil.py") -> pieces_rules.Piece:
    """Make a piece of one place."""
    return pieces_rules.Piece("jars", (pieces_rules.Place(path, line, line, text),))


# CORE - TESTS ---------------------------------------------------------------- #


class PiecesTest(unittest.TestCase):
    def test_the_hash_follows_the_text_and_the_path_and_not_the_lines(self) -> None:
        self.assertEqual(piece("boil()\n", 3).hash, piece("boil()\n", 90).hash)
        self.assertNotEqual(piece("boil()\n").hash, piece("stir()\n").hash)
        self.assertNotEqual(piece("boil()\n").hash, piece("boil()\n", path="jam/stir.py").hash)
        joined = [pieces_rules.Piece("jars", (pieces_rules.Place("a.md", line, line, "one"), pieces_rules.Place("b.py", line, line, "two"))) for line in (1, 7)]
        self.assertEqual(joined[0].hash, joined[1].hash)

    def test_the_hash_follows_what_an_excerpt_leaves_out(self) -> None:
        shown = [pieces_rules.Piece("jars", (pieces_rules.Place("a.py", 1, 9, "def boil():\n    ...\n", whole),)) for whole in ("def boil():\n    stir()\n", "def boil():\n    wait()\n")]
        self.assertEqual(shown[0].text, shown[1].text)
        self.assertNotEqual(shown[0].hash, shown[1].hash)

    def test_a_place_of_several_pieces_is_shown_and_counted_once_in_a_pack(self) -> None:
        shared = pieces_rules.Place("jam/boil.py", 1, 2, "b" * 20)
        pieces = [pieces_rules.Piece("jars", (pieces_rules.Place(name, 1, 1, "a"), shared)) for name in ("a.md", "b.md", "c.md")]
        self.assertEqual([len(pack) for pack in pieces_rules.split_pieces(pieces, len(pieces[0].text) + 2)], [3])
        first, second, third = pieces_rules.texts_in_pack(pieces)
        self.assertEqual(first, pieces[0].text)
        for text in (second, third):
            self.assertNotIn(shared.text, text)
            self.assertIn("piece 1", text)
            self.assertIn("jam/boil.py, lines 1 to 2", text)

    def test_a_piece_of_several_places_shows_each_under_its_path_and_lines(self) -> None:
        joined = pieces_rules.Piece("jars", (pieces_rules.Place("a.md", 2, 4, "one\n"), pieces_rules.Place("b.py", 7, 9, "two")))
        first, second = (line for line in joined.text.splitlines() if "a.md" in line or "b.py" in line)
        self.assertIn("2 to 4", first)
        self.assertIn("7 to 9", second)
        self.assertEqual((joined.path, joined.first_line, joined.last_line), ("a.md", 2, 4))

    def test_pieces_are_split_between_them_and_a_large_one_stands_alone(self) -> None:
        pieces = [piece("a" * 4), piece("b" * 4), piece("c" * 30), piece("d" * 4)]
        packs = pieces_rules.split_pieces(pieces, 10)
        self.assertEqual([[one.text[0] for one in pack] for pack in packs], [["a", "b"], ["c"], ["d"]])
        self.assertEqual(pieces_rules.split_pieces([], 10), [])

    def test_a_pack_gives_its_questions_first_and_each_piece_as_raw_text(self) -> None:
        shown = [{"id": 1, "hash": "a", "path": "a.py", "first_line": 5, "last_line": 6, "text": 'say("hi")\nsay("bye")\n'}]
        text = pieces_rules.pack_text([{"question": "Is it kind?", "evidence": "The words"}], shown, MARK)
        self.assertLess(text.index("Is it kind?"), text.index("a.py, lines 5 to 6"))
        self.assertIn('say("hi")\nsay("bye")\n', text)

    def test_a_piece_is_shown_with_its_marks_and_a_long_one_has_one_in_each_stretch(self) -> None:
        short, long = ({"id": number, "hash": "a", "path": "a.md", "first_line": 1, "last_line": 9, "text": text} for number, text in ((1, "One line.\n"), (2, "One line of many.\n" * (MARK // 8))))
        self.assertEqual(len(pieces_rules.piece_marks(short, MARK)), 1)
        self.assertGreater(len(pieces_rules.piece_marks(long, MARK)), 1)
        marks = [*pieces_rules.piece_marks(short, MARK), *pieces_rules.piece_marks(long, MARK)]
        self.assertEqual(len(set(marks)), len(marks))
        text = pieces_rules.pack_text([], [short, long], MARK, ["/jam"])
        places = [text.index(f"{mark} ===") for mark in marks]
        self.assertEqual(places, sorted(places))
        self.assertLess(text.index(marks[1]) - text.index("piece 2: a.md"), 2 * MARK)
        self.assertIn("- /jam\n", text)

    def test_a_text_with_place_lines_is_read_back_as_its_places(self) -> None:
        joined = pieces_rules.Piece("jars", (pieces_rules.Place("a.md", 2, 4, "one\n"), pieces_rules.Place("b.py", 7, 9, "two\n\nthree\n")))
        self.assertEqual(tuple(pieces_rules.read_places(joined.text)), joined.places)
        self.assertEqual(pieces_rules.read_places("--- a.md, lines 3 to 5 ---\none\n"), [pieces_rules.Place("a.md", 3, 5, "one\n")])
        self.assertEqual(pieces_rules.read_places("one\n--- a.md, lines 3 to 5 ---\ntwo\n"), [])


if __name__ == "__main__":
    unittest.main()
