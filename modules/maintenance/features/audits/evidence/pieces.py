"""The pieces of evidence that a reader judges: what a piece is, its hash, the split of pieces into packs, and the text of a pack that a reader gets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Mapping, Sequence, Set, Tuple

from lib.forms.audit_planted import PLACE_LINE, begins_with_a_place

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Place:
    """A stretch of one file, as a reader sees it: its path in the audited folder, its first and last line, and its text. Where the text is an excerpt, `whole` holds all that it stands for."""

    path: str
    first_line: int
    last_line: int
    text: str
    whole: str = ""


@dataclass(frozen=True)
class Piece:
    """What a reader judges as one: a place, or several places that belong together, the first of which names the piece. `source` is the module whose items alone judge the piece, or empty for every item of its pack."""

    pack: str
    places: Tuple[Place, ...]
    source: str = ""

    @property
    def path(self) -> str:
        """The path that names the piece."""
        return self.places[0].path

    @property
    def first_line(self) -> int:
        """The first line of the place that names the piece."""
        return self.places[0].first_line

    @property
    def last_line(self) -> int:
        """The last line of the place that names the piece."""
        return self.places[0].last_line

    @property
    def text(self) -> str:
        """The text of the piece: of its one place, or of each of its places under a line with its path and lines."""
        if len(self.places) == 1:
            return ended(self.places[0].text)
        return "\n".join(f"{place_line(place)}\n{ended(place.text)}" for place in self.places)

    @property
    def hash(self) -> str:
        """The hash of the paths and the texts of the piece, with all that an excerpt stands for. Its line numbers are left out, so that a change above a place does not change it."""
        return text_hash(*(part for place in self.places for part in (place.path, ended(place.text), place.whole)))


# CONSTANTS ---------------------------------------------------------------- #

HASH_DIGITS = 24
PART_MARK = "\0"
SHOWN_BEFORE = "(as in piece {number})"
# A piece is shown with one mark for each stretch of this many characters, so that its marks show how far a reader read.
MARK_CHARS = 12000
MARK_DIGITS = 4
MARK_SALT = "mark"

# HELPERS ---------------------------------------------------------------- #


def ended(text: str) -> str:
    """Give a text with one line break at its end."""
    return text.rstrip("\n") + "\n"


def text_hash(*parts: str) -> str:
    """Give the first digits of the SHA-256 of some texts, in hexadecimal."""
    return hashlib.sha256(PART_MARK.join(parts).encode("utf-8", "surrogateescape")).hexdigest()[:HASH_DIGITS]


def place_line(place: Place) -> str:
    """Give the line above one place of a piece that has several, which `PLACE_LINE` reads."""
    return f"--- {place.path}, lines {place.first_line} to {place.last_line} ---"


def piece_line(number: int, path: str, first_line: int, last_line: int) -> str:
    """Give the line above a piece in the text of a pack."""
    return f"=== piece {number}: {path}, lines {first_line} to {last_line} ==="


def read_places(text: str) -> List[Place]:
    """Give the places of a text that begins with a line with a path and its lines, one for each such line, or none for another text."""
    lines = list(PLACE_LINE.finditer(text)) if begins_with_a_place(text) else []
    ends = [*(line.start() for line in lines[1:]), len(text)]
    return [Place(line["path"], int(line["first"]), int(line["last"]), ended(text[line.end() : end].lstrip("\n"))) for line, end in zip(lines, ends)]


def _stretches(text: str) -> List[str]:
    """Split a text between its lines into stretches, each the first that reaches the length of a mark."""
    found = [""]
    for line in text.splitlines(keepends=True):
        if len(found[-1]) >= MARK_CHARS:
            found.append("")
        found[-1] += line
    return found


# CORE - PACKS ---------------------------------------------------------------- #


def split_pieces(pieces: Sequence[Piece], limit: int) -> List[List[Piece]]:
    """Split pieces, in their order, into packs of at most `limit` characters, counting once a place that several pieces of a pack hold. A piece over the limit is a pack of its own."""
    packs: List[List[Piece]] = []
    used = 0
    held: Set[Place] = set()
    for piece in pieces:
        size = sum(len(place.text) for place in piece.places if place not in held)
        if not packs or used + size > limit:
            packs.append([])
            used, held = 0, set()
            size = len(piece.text)
        packs[-1].append(piece)
        used += size
        held.update(piece.places[1:])
    return packs


def texts_in_pack(pieces: Sequence[Piece]) -> List[str]:
    """Give the text of each piece of a pack, with a place after its first that an earlier piece shows replaced by the number of that piece, counted from 1."""
    shown: Dict[Place, int] = {}
    texts: List[str] = []
    for number, piece in enumerate(pieces, start=1):
        first, *others = piece.places
        places = [first, *(replace(place, text=SHOWN_BEFORE.format(number=shown[place])) if place in shown else place for place in others)]
        texts.append(replace(piece, places=tuple(places)).text)
        for place in others:
            shown.setdefault(place, number)
    return texts


def piece_marks(piece: Mapping[str, Any]) -> List[str]:
    """Give the marks of a piece, as an inventory holds it, in their order: one for each stretch of its text."""
    return [text_hash(MARK_SALT, str(piece["id"]), piece["hash"], str(number))[:MARK_DIGITS] for number in range(len(_stretches(piece["text"])))]


def shown_piece(piece: Mapping[str, Any]) -> str:
    """Give the text of a piece, as an inventory holds it, with a mark after each stretch of it."""
    return "".join(f"{ended(stretch)}=== mark of piece {piece['id']}: {mark} ===\n" for stretch, mark in zip(_stretches(piece["text"]), piece_marks(piece)))


def pack_text(items: Sequence[Mapping[str, str]], pieces: Sequence[Mapping[str, Any]], roots: Sequence[str] = ()) -> str:
    """Write a pack as a reader gets it: the folders that its paths start from, its questions, numbered in their order, then each piece, as an inventory holds it, between a line with its number, its path, and its lines, and its marks."""
    questions = [f"{number}. {item['question']}\n   What to quote: {item['evidence']}" for number, item in enumerate(items, start=1)]
    shown = [f"{piece_line(piece['id'], piece['path'], piece['first_line'], piece['last_line'])}\n{shown_piece(piece)}" for piece in pieces]
    return "\n".join([*(["FOLDERS", "", *(f"- {root}" for root in roots), ""] if roots else []), "QUESTIONS", "", *questions, "", "PIECES", "", *shown])
