"""One run of the gate on the folder of an audit run: the ledger of each pack is checked, a refused one is set aside for a fresh reader, the verdicts of the packs that passed are kept, and their breaks go to a second reader.

In the run folder, `inventory.json` and the pack files are written by `prepare`, `<pack>.json` by the reader of a pack, `second-<n>.md` by the gate, `second-<n>.json` by the second reader of that file, and `refused/<pack>-<n>.json` are the ledgers set aside.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from lib.documents.documents import read_json_document
from lib.files.files import once_closed, write_whole

from .packs import PACK_FILE_SUFFIX, planted_in
from .planted_pieces import Expected
from .evidence.ledgers import REASON_FIELD, VERDICT_FIELD, Break, break_id, breaks_of, ledger_problems, misjudged_questions, place_of_quote, read_answers, usable_answers
from .evidence.pieces import ended, piece_line
from .rules.run_folder import INVENTORY_FILE
from .verdict_store import BREAKS, keep_in_file, new_verdict

# TYPES ---------------------------------------------------------------- #


@dataclass
class PackReading:
    """How the reading of a pack stands: whether it is waited for, passed, or refused for good, with why, its breaks, and the numbers of the pieces that count."""

    pack: Mapping[str, Any]
    state: str
    problems: List[str] = field(default_factory=list)
    breaks: Dict[str, Break] = field(default_factory=dict)
    counted: List[int] = field(default_factory=list)


@dataclass
class GateRun:
    """What the gate found in a run folder: the reading of each pack, the answers on the breaks, what is wrong with the other answers, the files handed to a second reader, and where a store of verdicts that could not be read was moved."""

    readings: List[PackReading]
    answers: Dict[str, dict] = field(default_factory=dict)
    answer_problems: List[str] = field(default_factory=list)
    second_files: List[Path] = field(default_factory=list)
    set_aside: Optional[Path] = None

    def in_state(self, state: str) -> List[PackReading]:
        """Give the readings in a state."""
        return [reading for reading in self.readings if reading.state == state]

    @property
    def breaks(self) -> Dict[str, Tuple[PackReading, Break]]:
        """The breaks of the packs that passed, by their id, each with its reading."""
        return {name: (reading, one) for reading in self.in_state(PASSED) for name, one in reading.breaks.items()}

    @property
    def is_over(self) -> bool:
        """Tell whether no pack waits for a reader and no break for an answer."""
        return not self.in_state(WAITS) and set(self.answers) >= set(self.breaks)


# CONSTANTS ---------------------------------------------------------------- #

WAITS = "waits"
PASSED = "passed"
NOT_READ = "not read"

LEDGER_SUFFIX = ".json"
REFUSED_FOLDER = "refused"
SECOND_NAME = "second-{number}"
SECOND_PATTERN = "second-*"
# How many readers read a pack before it is reported as not read.
MOST_READINGS = 3

NO_LEDGER = "it has no ledger yet"
REFUSED_FOR_GOOD = f"{MOST_READINGS} readings were refused"
NOT_PROVEN = "its judgments are not reliable"
IS_OUTDATED = "what proves its questions changed after the run was prepared: prepare a new run"

INVENTORY_FIELDS = {"folder": str, "roots": list, "homes": list, "sources": dict, "packs": list, "pack": int, "mark": int, "shown_piece": int, "shown_problems": int, "kept_runs": int, "store": str, "live": list, "tier": str}

# HELPERS ---------------------------------------------------------------- #


def read_inventory(run_folder: Path) -> Tuple[Optional[dict], str]:
    """Read the inventory of a run folder, giving it, or None and why it cannot be used."""
    file = Path(run_folder) / INVENTORY_FILE
    inventory, problem = read_json_document(file)
    if problem:
        return None, f"{file} {problem}"
    if not isinstance(inventory, dict) or not all(isinstance(inventory.get(name), kind) for name, kind in INVENTORY_FIELDS.items()):
        return None, f"{file} is no inventory of packs"
    return inventory, ""


def ledger_file(run_folder: Path, pack: Mapping[str, Any]) -> Path:
    """Give the file that the reader of a pack writes."""
    return Path(run_folder) / f"{pack['id']}{LEDGER_SUFFIX}"


def pack_file(run_folder: Path, pack: Mapping[str, Any]) -> Path:
    """Give the file that the reader of a pack reads."""
    return Path(run_folder) / f"{pack['id']}{PACK_FILE_SUFFIX}"


def shown_problems(problems: Sequence[str], most: int) -> str:
    """Write the first problems of a pack on one line, at most `most` of them, with how many more there are."""
    more = len(problems) - most
    return "; ".join([*problems[:most], *([f"and {more} more"] if more > 0 else [])])


def refused_files(run_folder: Path, pack: Mapping[str, Any]) -> List[Path]:
    """List the ledgers of a pack that were set aside."""
    folder = Path(run_folder) / REFUSED_FOLDER
    return [file for number in range(1, MOST_READINGS + 1) for file in [folder / f"{pack['id']}-{number}{LEDGER_SUFFIX}"] if file.is_file()]


def _set_aside(run_folder: Path, pack: Mapping[str, Any]) -> int:
    """Move the ledger of a pack to the refused ones, and give how many readings of the pack were refused."""
    number = len(refused_files(run_folder, pack)) + 1
    place = Path(run_folder) / REFUSED_FOLDER / f"{pack['id']}-{number}{LEDGER_SUFFIX}"
    place.parent.mkdir(exist_ok=True)
    once_closed(lambda: ledger_file(run_folder, pack).replace(place))
    return number


# CORE - READINGS ---------------------------------------------------------------- #


def read_ledger(file: Path, inventory: Mapping[str, Any], pack: Mapping[str, Any]) -> Tuple[List[Break], List[str]]:
    """Read a ledger of a pack, giving its breaks, or none and what is wrong with its form and its evidence."""
    ledger, problem = read_answers(file)
    problems = [problem] if ledger is None else ledger_problems(pack, ledger, inventory["roots"], inventory["mark"])
    return ([], problems) if ledger is None or problems else (breaks_of(ledger), [])


def misjudged_items(pack: Mapping[str, Any], planted: Mapping[int, Sequence[Expected]], breaks: Sequence[Break]) -> List[str]:
    """Give the names of the items on which a planted piece of a pack is judged wrong."""
    questions = {item["id"]: number for number, item in enumerate(pack["items"], start=1)}
    expected = {piece: {questions[one.item]: one.verdict == BREAKS for one in wanted} for piece, wanted in planted.items()}
    return [pack["items"][question - 1]["name"] for question in misjudged_questions(expected, breaks)]


def check_pack(run_folder: Path, inventory: Mapping[str, Any], pack: Mapping[str, Any]) -> PackReading:
    """Check the ledger of a pack, setting a refused one aside. A pack refused as often as it may be read is not read."""
    if not ledger_file(run_folder, pack).is_file():
        is_waited_for = len(refused_files(run_folder, pack)) < MOST_READINGS
        return PackReading(pack, WAITS, [NO_LEDGER]) if is_waited_for else PackReading(pack, NOT_READ, [REFUSED_FOR_GOOD])
    planted, is_as_prepared = planted_in(inventory, pack)
    if not is_as_prepared:
        return PackReading(pack, NOT_READ, [IS_OUTDATED])
    breaks, problems = read_ledger(ledger_file(run_folder, pack), inventory, pack)
    if not problems and misjudged_items(pack, planted, breaks):
        problems = [NOT_PROVEN]
    if problems:
        return PackReading(pack, WAITS, problems) if _set_aside(run_folder, pack) < MOST_READINGS else PackReading(pack, NOT_READ, [REFUSED_FOR_GOOD])
    counted = [piece["id"] for piece in pack["pieces"] if piece["id"] not in planted]
    return PackReading(pack, PASSED, [], {break_id(pack["id"], one): one for one in breaks if one.piece not in planted}, counted)


# CORE - THE SECOND READER ---------------------------------------------------------------- #


def read_second_answers(run_folder: Path, breaks: Mapping[str, Break]) -> Tuple[Dict[str, dict], List[str]]:
    """Read every file of answers of a run, giving the usable ones by break, a later file before an earlier one, with a line for each other one that no usable answer replaces."""
    found: Dict[str, dict] = {}
    problems: List[Tuple[str, str]] = []
    for file in _second_files(run_folder, LEDGER_SUFFIX):
        answers, problem = read_answers(file)
        usable, wrong = usable_answers(breaks, answers) if answers is not None else ({}, [problem])
        found.update(usable)
        problems.extend((line.split(" ", 1)[0], f"{file.name}: {line}" if answers is not None else line) for line in wrong)
    is_settled = set(found) >= set(breaks)
    return found, [] if is_settled else [line for name, line in problems if name not in found]


def _second_files(run_folder: Path, suffix: str) -> List[Path]:
    """List the files of the second reader with a suffix, in the order of their numbers."""
    return sorted(Path(run_folder).glob(f"{SECOND_PATTERN}{suffix}"), key=lambda file: (len(file.name), file.name))


def _break_text(inventory: Mapping[str, Any], reading: PackReading, name: str, one: Break) -> str:
    """Write one break as the second reader gets it: its question, the place, the piece or, for a longer one than is shown, where to open it, the quote, and the reason."""
    piece = next(piece for piece in reading.pack["pieces"] if piece["id"] == one.piece)
    path, line = place_of_quote(piece, one.quote, inventory["roots"])
    shown = ended(piece["text"]) if len(piece["text"]) <= inventory["shown_piece"] else f"The piece is long: open {path} at line {line}.\n"
    item = reading.pack["items"][one.question - 1]
    return f"=== break {name}: {path}, line {line} ===\nQuestion: {item['question']}\nQuote: {one.quote}\nReason: {one.reason}\n{piece_line(one.piece, piece['path'], piece['first_line'], piece['last_line'])}\n{shown}"


def hand_out_breaks(run_folder: Path, inventory: Mapping[str, Any], run: GateRun) -> List[Path]:
    """Write the breaks without an answer into files for a second reader, each up to the size of a pack, in place of the files that no one has answered."""
    answered = {file.stem for file in _second_files(run_folder, LEDGER_SUFFIX)}
    for file in _second_files(run_folder, PACK_FILE_SUFFIX):
        if file.stem not in answered:
            once_closed(file.unlink)
    texts = [_break_text(inventory, reading, name, one) for name, (reading, one) in run.breaks.items() if name not in run.answers]
    groups: List[List[str]] = []
    for text in texts:
        if not groups or sum(map(len, groups[-1])) + len(text) > inventory["pack"]:
            groups.append([])
        groups[-1].append(text)
    first = 1 + max((int(name.rpartition("-")[2]) for name in answered if name.rpartition("-")[2].isdecimal()), default=0)
    files = []
    for number, group in enumerate(groups, start=first):
        file = Path(run_folder) / f"{SECOND_NAME.format(number=number)}{PACK_FILE_SUFFIX}"
        write_whole(file, "\n".join(["FOLDERS", "", *(f"- {root}" for root in inventory["roots"]), "", "BREAKS", "", *group]))
        files.append(file)
    return files


# CORE - VERDICTS ---------------------------------------------------------------- #


def _judged_break(inventory: Mapping[str, Any], piece: Mapping[str, Any], one: Break, answer: Mapping[str, str]) -> dict:
    """Give a break as the verdicts keep it, with the file that holds its quote and what the second reader said."""
    path, _line = place_of_quote(piece, one.quote, inventory["roots"])
    return {"path": path, "quote": one.quote, "reason": one.reason, "second": answer[VERDICT_FIELD], "second_reason": answer[REASON_FIELD]}


def settled_verdicts(inventory: Mapping[str, Any], run: GateRun) -> Dict[str, dict]:
    """Give the verdicts of the packs that passed, by their key, without those that still have a break with no answer."""
    judged: Dict[str, dict] = {}
    for reading in run.in_state(PASSED):
        for piece in (piece for piece in reading.pack["pieces"] if piece["id"] in reading.counted):
            for question, item in enumerate(reading.pack["items"], start=1):
                breaks = {name: one for name, one in reading.breaks.items() if (one.piece, one.question) == (piece["id"], question)}
                if set(breaks) <= set(run.answers):
                    stated = [_judged_break(inventory, piece, one, run.answers[name]) for name, one in breaks.items()]
                    judged.update(new_verdict(piece, reading.pack["name"], item, inventory["tier"], stated))
    return judged


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run_gate(run_folder: Path, inventory: Mapping[str, Any]) -> GateRun:
    """Check every pack of a run, keep what is settled, and hand out the breaks that wait for an answer. The state of the files is kept only once every pack passed and every break is answered."""
    run = GateRun([check_pack(run_folder, inventory, pack) for pack in inventory["packs"]])
    run.answers, run.answer_problems = read_second_answers(run_folder, {name: one for name, (_reading, one) in run.breaks.items()})
    is_whole = run.is_over and not run.in_state(NOT_READ)
    run.set_aside = keep_in_file(Path(inventory["store"]), settled_verdicts(inventory, run), inventory["live"], inventory.get("files") if is_whole else None)
    run.second_files = hand_out_breaks(run_folder, inventory, run)
    return run
