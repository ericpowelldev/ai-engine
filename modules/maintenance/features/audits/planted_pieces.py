"""The planted pieces of a pack: invented texts that break or keep what an item asks for, made into pieces that look like the ones that the pack gathers from its target."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Dict, List, Mapping, Sequence, Tuple

from baseline.file_names import MODULE_FILE_NAME
from lib.documents.item import README_FILE
from lib.forms.audit_planted import BREAKS_FIELD, ITEM_FIELD, KEEPS_FIELD, PATH_FIELD, read_planted

from .collectors import EVERYTHING, FORMS_FOLDER
from .evidence.pieces import Piece, Place, read_places, text_hash
from .target import AuditTarget
from .verdict_store import BREAKS, HOLDS

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Expected:
    """What a planted piece has to be judged: for one item of its pack, that it breaks or that it holds."""

    item: str
    verdict: str


@dataclass(frozen=True)
class Planted:
    """The planted pairs of the modules whose items judge a target, by the id of the item that each pair proves, with the folder of the target and the places in it that hold the folders of a module."""

    pairs: Mapping[str, List[dict]]
    folder: Path
    homes: Sequence[str]


# CONSTANTS ---------------------------------------------------------------- #

# A piece of these packs stands for a whole file, so its first place starts at the first line.
WHOLE_FILE_PACKS = ("content", "documents", EVERYTHING, "placement", "texts")
# A piece of this pack is an outline, which has fewer lines than its file.
OUTLINE_PACK = "placement"
# The lines that a planted function is said to start at, and the most lines that one mark of left-out code stands for.
FIRST_PLANTED_LINES = range(12, 240)
MOST_HIDDEN_LINES = 12
MOST_OUTLINED_LINES = 160
LEFT_OUT = re.compile(r"^\s*\.\.\.$", re.MULTILINE)
LINE_SALT = "line"
# Each piece of this pack starts in the same file, `module.json`.
ONE_FILE_PACK = "options"
# The two pieces of a pair that name one path are shown at two, the second with one of these words in its name.
OTHER_NAMES = ("lines", "names", "parts", "state", "steps")

# HELPERS ---------------------------------------------------------------- #


def number_from(limit: int, *parts: str) -> int:
    """Give a whole number below a limit, fixed by the hash of some texts."""
    return int(text_hash(*parts), 16) % limit


def module_homes(target: AuditTarget) -> List[str]:
    """Give the places in a target that hold the folders of a module: the target itself, then the folder of each `module.json` in it, the nearest first."""
    found = {path.parent.relative_to(target.folder).as_posix() for path in target.files((MODULE_FILE_NAME,), with_tests=False) if path.name == MODULE_FILE_NAME}
    return ["", *sorted(found - {"."}, key=lambda home: (home.count("/"), home))]


def _existing_parts(folder: Path, path: str) -> int:
    """Count the leading parts of a path that exist in a folder."""
    parts = PurePosixPath(path).parts
    return next((number for number in range(len(parts), 0, -1) if folder.joinpath(*parts[:number]).exists()), 0)


def path_in_target(path: str, folder: Path, homes: Sequence[str]) -> str:
    """Give the path at which a target would hold a file of a module: in the home that has the most of its folders, the first one when several do."""
    home = max(homes, key=lambda home: _existing_parts(folder / home, path))
    return f"{home}/{path}" if home else path


def other_path(path: str, text: str) -> str:
    """Give a second path beside one: another name for its file, or for the folder that a README describes."""
    word = OTHER_NAMES[number_from(len(OTHER_NAMES), path, text)]
    place = PurePosixPath(path)
    if place.name == README_FILE and place.parent.name:
        return (place.parent.with_name(f"{place.parent.name}-{word}") / place.name).as_posix()
    mark = "_" if place.suffix == ".py" else "-"
    return place.with_name(f"{place.stem}{mark}{word}{place.suffix}").as_posix()


# CORE - PLANTED PIECES ---------------------------------------------------------------- #


def read_planted_pairs(sources: Mapping[str, Path], items: Sequence[dict]) -> Tuple[Dict[str, List[dict]], List[str]]:
    """Read the planted pairs of the modules that bring the items, by the item's id, with a line for each pair that is left out."""
    pairs: Dict[str, List[dict]] = {item["id"]: [] for item in items}
    problems: List[str] = []
    for key, folder in sources.items():
        found, wrong = read_planted(folder)
        problems.extend(f"{folder}: {problem}" for problem in wrong)
        for item in (item for item in items if item["source"] == key):
            pairs[item["id"]].extend(pair for pair in found if pair[ITEM_FIELD] == item["name"])
    return pairs, problems


def pairs_of_pack(planted: Planted, items: Sequence[dict], name: str, position: int, count: int) -> List[Tuple[str, dict]]:
    """Give the pairs planted in one of the packs of a name, each with its item's id: every pair of its items, and in the full read a share, so that each pack has one and each pair is in a pack."""
    pairs = [(item["id"], pair) for item in items for pair in planted.pairs.get(item["id"], ())]
    if name != EVERYTHING or not pairs:
        return pairs
    return [pair for number, pair in enumerate(pairs) if number % count == position % count or number == position % len(pairs)]


def planted_place(pack: str, path: str, text: str) -> Place:
    """Give the place of a planted text that does not say its place: from the first line for a whole file, else at lines fixed by its hash. Left-out code makes the lines more than the text has."""
    shown = max(len(text.splitlines()), 1)
    is_whole = pack in WHOLE_FILE_PACKS or PurePosixPath(path).parent == PurePosixPath(FORMS_FOLDER.as_posix())
    first = 1 if is_whole else FIRST_PLANTED_LINES[number_from(len(FIRST_PLANTED_LINES), LINE_SALT, path, text)]
    hidden = len(LEFT_OUT.findall(text)) * (1 + number_from(MOST_HIDDEN_LINES, path, text))
    if pack == OUTLINE_PACK:
        hidden += number_from(MOST_OUTLINED_LINES, path, text)
    return Place(path, first, first + shown - 1 + hidden, text)


def planted_piece(pack: str, path: str, text: str, planted: Planted) -> Piece:
    """Make a piece of a planted text, at the places that its own lines say, or at one place of the path, each where the target would hold it."""
    places = read_places(text) or [planted_place(pack, path, text)]
    return Piece(pack, tuple(replace(place, path=path_in_target(place.path, planted.folder, planted.homes)) for place in places))


def planted_pieces(pack: str, pairs: Sequence[Tuple[str, dict]], planted: Planted) -> List[Tuple[Piece, Expected]]:
    """Make the two pieces of each pair, each with what it has to be judged. Two that name one path are shown at two, but for the pack whose pieces share a file."""
    found: List[Tuple[Piece, Expected]] = []
    for item, pair in pairs:
        breaks, keeps = (planted_piece(pack, pair[PATH_FIELD], pair[field], planted) for field in (BREAKS_FIELD, KEEPS_FIELD))
        if breaks.path == keeps.path and pack != ONE_FILE_PACK:
            first, *others = keeps.places
            keeps = replace(keeps, places=(replace(first, path=other_path(first.path, first.text)), *others))
        found.extend([(breaks, Expected(item, BREAKS)), (keeps, Expected(item, HOLDS))])
    return found
