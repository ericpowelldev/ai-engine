"""The gate's checks: whether a reader's ledger judges every piece of a pack on every question with evidence that the pack holds, whether its planted pieces are judged right, and whether a second reader answered every break.

- A ledger is `{"pieces": {<piece>: <marks>}, "questions": {<question>: [<break>, ...]}}`, with the numbers that the pack shows. The marks of a piece stand after its text. A break is `{"piece", "quote", "reason"}`, and a piece that a question does not list holds for it.
- The answers of a second reader are `{<break id>: {"verdict": "kept" or "dropped", "reason"}}`.
A quote matches with each run of white space taken as one space.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Dict, List, Mapping, Optional, Sequence, Tuple

from lib.forms.audit_planted import PLACE_LINE
from lib.forms.handed import is_text

from ..rules.files import read_lines
from .pieces import SHOWN_BEFORE, piece_marks, text_hash

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Break:
    """What a reader says breaks: the numbers of the piece and of the question, the quote that shows it, and the reason."""

    piece: int
    question: int
    quote: str
    reason: str


# CONSTANTS ---------------------------------------------------------------- #

PIECES_FIELD = "pieces"
QUESTIONS_FIELD = "questions"
PIECE_FIELD = "piece"
QUOTE_FIELD = "quote"
REASON_FIELD = "reason"
VERDICT_FIELD = "verdict"
KEPT = "kept"
DROPPED = "dropped"

# A shorter quote has to be a whole line, since a few characters are found in almost any piece.
LEAST_QUOTE_CHARS = 12
LEAST_REASON_WORDS = 3
BREAK_ID_DIGITS = 6
SHOWN_CHARS = 60

# The line that stands for a place which an earlier piece shows.
SHOWN_BEFORE_LINE = re.compile(rf"^{re.escape(SHOWN_BEFORE).replace(re.escape('{number}'), '[0-9]+')}$", re.MULTILINE)

# HELPERS ---------------------------------------------------------------- #


def normalize(text: str) -> str:
    """Collapse every run of white space to one space, so that a quote matches across line breaks."""
    return " ".join(text.split())


def number_of(value: object) -> Optional[int]:
    """Give the number that a value of a ledger states, as a number or as digits, or None."""
    text = str(value).strip()
    return int(text) if isinstance(value, (int, str)) and text.isdecimal() else None


def _shorten(text: str) -> str:
    """Show the start of a text on one line."""
    line = normalize(text)
    return line if len(line) <= SHOWN_CHARS else f"{line[:SHOWN_CHARS]}..."


def _object_named_once(pairs: List[Tuple[str, Any]]) -> dict:
    """Give the object of some names and values, refusing a name that comes twice, whose first value would be lost."""
    names = [name for name, _value in pairs]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError(f"it names {', '.join(repeated)} twice in one object")
    return dict(pairs)


def read_answers(file: Path) -> Tuple[Optional[dict], str]:
    """Read the file that a reader wrote, giving its JSON object, or None and what is wrong with it."""
    try:
        value = json.loads(Path(file).read_text(encoding="utf-8-sig"), object_pairs_hook=_object_named_once)
    except (OSError, ValueError) as error:
        return None, f"{Path(file).name} cannot be read: {error}"
    return (value, "") if isinstance(value, dict) else (None, f"{Path(file).name} does not hold an object")


# CORE - EVIDENCE ---------------------------------------------------------------- #


def _place_lines(place: Mapping[str, Any], roots: Sequence[str]) -> List[List[str]]:
    """Read the lines of a place from each folder that holds its file."""
    found = [read_lines(Path(root) / place["path"]) for root in roots if (Path(root) / place["path"]).is_file()]
    return [lines[place["first_line"] - 1 : place["last_line"]] for lines in found]


def evidence_lines(piece: Mapping[str, Any], roots: Sequence[str]) -> List[List[str]]:
    """Give the lines that a quote of a piece may come from: those that the pack shows, without the ones that only name a place, then those of each place as its file has them."""
    shown = SHOWN_BEFORE_LINE.sub("", PLACE_LINE.sub("", piece["text"])).splitlines()
    return [shown, *(lines for place in piece["places"] for lines in _place_lines(place, roots))]


def quote_problem(quote: object, sources: Sequence[Sequence[str]]) -> str:
    """Give what is wrong with a quote of a piece whose lines are given, or an empty text."""
    if not is_text(quote):
        return "has no quote"
    wanted = normalize(str(quote))
    if not any(wanted in normalize("\n".join(lines)) for lines in sources):
        return f"quotes what its piece does not hold: {_shorten(wanted)}"
    is_line = any(wanted == normalize(line) for lines in sources for line in lines) and any(character.isalnum() for character in wanted)
    return "" if len(wanted) >= LEAST_QUOTE_CHARS or is_line else f"quotes too little to show anything: {wanted}"


def reason_problem(reason: object, quote: object = "") -> str:
    """Give what is wrong with a reason, or an empty text."""
    if not is_text(reason):
        return "has no reason"
    if len(str(reason).split()) < LEAST_REASON_WORDS or normalize(str(reason)) == normalize(str(quote)):
        return f"has a reason that says nothing: {_shorten(str(reason))}"
    return ""


def place_of_quote(piece: Mapping[str, Any], quote: str, roots: Sequence[str]) -> Tuple[str, int]:
    """Give the path and the line where a quote of a piece starts, or the path and the first line of the piece when only its excerpt holds the quote."""
    wanted = normalize(quote)
    for place in piece["places"]:
        for lines in _place_lines(place, roots):
            if wanted not in normalize("\n".join(lines)):
                continue
            first, after = 0, len(lines)
            while after - first > 1:
                middle = (first + after) // 2
                first, after = (middle, after) if wanted in normalize("\n".join(lines[middle:])) else (first, middle)
            return place["path"], place["first_line"] + first
    return piece["path"], piece["first_line"]


# CORE - THE LEDGER ---------------------------------------------------------------- #


def _key_problems(stated: object, known: Collection[int], field: str) -> List[str]:
    """Refuse a field that is no object, each number of the pack that it lacks, and each name in it that is none of the pack's numbers."""
    if not isinstance(stated, dict):
        return [f"the ledger has no object {field}"]
    word = field.rstrip("s")
    numbers = [number_of(name) for name in stated]
    return [f"{word} {number} is missing" for number in known if number not in numbers] + [f"{word} {name} is not in the pack" for name, number in zip(stated, numbers) if number not in known]


def _mark_problems(pack: Mapping[str, Any], stated: Mapping[str, Any], mark: int) -> List[str]:
    """Refuse each piece whose marks are not the ones that the pack shows after it."""
    marks = {number_of(name): value for name, value in stated.items()}
    return [f"piece {piece['id']} has other marks than the pack" for piece in pack["pieces"] if piece["id"] in marks and str(marks[piece["id"]]).lower().split() != piece_marks(piece, mark)]


def _break_problems(pack: Mapping[str, Any], stated: Mapping[str, Any], roots: Sequence[str]) -> List[str]:
    """Refuse each break that names no piece of the pack, and each with a quote or a reason that shows nothing."""
    pieces = {piece["id"]: piece for piece in pack["pieces"]}
    sources: Dict[int, List[List[str]]] = {}
    problems: List[str] = []
    for question, breaks in stated.items():
        if not isinstance(breaks, list):
            problems.append(f"question {question} has no list of breaks")
            continue
        for one in breaks:
            number = number_of(one.get(PIECE_FIELD)) if isinstance(one, dict) else None
            if number not in pieces:
                problems.append(f"question {question} has a break that names no piece of the pack")
                continue
            sources.setdefault(number, evidence_lines(pieces[number], roots))
            found = [quote_problem(one.get(QUOTE_FIELD), sources[number]), reason_problem(one.get(REASON_FIELD), one.get(QUOTE_FIELD))]
            problems.extend(f"question {question}, piece {number}: the break {problem}" for problem in found if problem)
    return problems


def ledger_problems(pack: Mapping[str, Any], ledger: Mapping[str, Any], roots: Sequence[str], mark: int) -> List[str]:
    """Say what is wrong with the form and the evidence of a ledger: a piece or a question that is missing or unknown, marks that differ, and a break that shows nothing."""
    pieces, questions = ledger.get(PIECES_FIELD), ledger.get(QUESTIONS_FIELD)
    problems = _key_problems(pieces, [piece["id"] for piece in pack["pieces"]], PIECES_FIELD) + _key_problems(questions, range(1, len(pack["items"]) + 1), QUESTIONS_FIELD)
    if isinstance(pieces, dict):
        problems += _mark_problems(pack, pieces, mark)
    if isinstance(questions, dict):
        problems += _break_problems(pack, questions, roots)
    return problems


def breaks_of(ledger: Mapping[str, Any]) -> List[Break]:
    """Give the breaks of a ledger without a problem, each one once."""
    found = [Break(int(one[PIECE_FIELD]), int(question), one[QUOTE_FIELD].strip(), one[REASON_FIELD].strip()) for question, breaks in ledger[QUESTIONS_FIELD].items() for one in breaks]
    return list({(one.piece, one.question, normalize(one.quote)): one for one in found}.values())


def misjudged_questions(expected: Mapping[int, Mapping[int, bool]], breaks: Sequence[Break]) -> List[int]:
    """Give the questions on which a planted piece is judged wrong, from what each planted piece, by its number, has to be judged on a question: that it breaks, or that it holds."""
    broken = {(one.piece, one.question) for one in breaks}
    return sorted({question for piece, wanted in expected.items() for question, has_to_break in wanted.items() if ((piece, question) in broken) != has_to_break})


# CORE - THE SECOND READER ---------------------------------------------------------------- #


def break_id(pack: str, one: Break) -> str:
    """Give the id of a break, which stays with its pack, its piece, its question, and its quote."""
    return f"{pack}/{text_hash(str(one.piece), str(one.question), normalize(one.quote))[:BREAK_ID_DIGITS]}"


def usable_answers(breaks: Mapping[str, Break], answers: Mapping[str, Any]) -> Tuple[Dict[str, dict], List[str]]:
    """Give the answers of a second reader that settle a break, by its id, with a line for each other one: for no break, with no verdict, or with a reason that is not its own."""
    given = [normalize(str(answer.get(REASON_FIELD))) for answer in answers.values() if isinstance(answer, dict)]
    usable: Dict[str, dict] = {}
    problems: List[str] = []
    for name, answer in answers.items():
        if name not in breaks:
            problem = "is no break of this run"
        elif not isinstance(answer, dict) or answer.get(VERDICT_FIELD) not in (KEPT, DROPPED):
            problem = f"has no {VERDICT_FIELD}, which is {KEPT} or {DROPPED}"
        else:
            problem = reason_problem(answer.get(REASON_FIELD), breaks[name].reason)
            if not problem and given.count(normalize(answer[REASON_FIELD])) > 1:
                problem = "has the same reason as another break"
        if problem:
            problems.append(f"{name} {problem}")
        else:
            usable[name] = {VERDICT_FIELD: answer[VERDICT_FIELD], REASON_FIELD: answer[REASON_FIELD].strip()}
    return usable, problems
