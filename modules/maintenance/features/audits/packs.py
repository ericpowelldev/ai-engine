"""The packs of a run: the pieces that no kept verdict answers, split by size, each pack with its questions and with planted pieces that look like the others, and the inventory that the gate checks answers against."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple, Union

from lib.files.files import write_whole
from lib.forms.audit_items import DEFAULT_PACK, NAME_FIELD, OPENS_FIELD, PACK_FIELD, PRINCIPLE_FIELD

from .collectors import EVERYTHING, PACK_NAMES, Evidence, gather
from .evidence.openings import Openings
from .planted_pieces import Expected, Planted, module_homes, pairs_of_pack, planted_pieces, read_planted_pairs
from .evidence.pieces import Piece, Place, pack_text, split_pieces, text_hash, texts_in_pack
from .verdict_store import kept_breaks, verdict_key

# CONSTANTS ---------------------------------------------------------------- #

PACK_FILE_SUFFIX = ".md"
PACK_ID = "{name}-{number}"
ORDER_SALT = "order"
PROOF_SALT = "proof"

# HELPERS ---------------------------------------------------------------- #


def pack_of(item: Mapping[str, str]) -> str:
    """Give the pack that an item is answered from."""
    return item.get(PACK_FIELD, DEFAULT_PACK)


def items_of_pack(items: Sequence[dict], pack: str, source: str) -> List[dict]:
    """Give the items that judge the pieces of a pack: all of them for the full read, else those of the pack, and only those of the source when the piece names one."""
    return [item for item in items if (pack == EVERYTHING or pack_of(item) == pack) and source in ("", item["source"])]


# CORE - PACKS ---------------------------------------------------------------- #


def proof_of(pieces: Sequence[Tuple[Piece, Expected]]) -> str:
    """Give the text that a pack holds for its planted pieces, which changes with any of them."""
    return text_hash(PROOF_SALT, *sorted({piece.hash for piece, _expected in pieces}))


def planted_in(inventory: Mapping[str, Any], pack: Mapping[str, Any]) -> Tuple[Dict[int, List[Expected]], bool]:
    """Tell which pieces of a pack of an inventory are planted, by their number, and what each has to be judged, from the planted files as they are now. Tells too whether they are still the ones that the pack was made with."""
    pairs, _problems = read_planted_pairs({key: Path(folder) for key, folder in inventory["sources"].items()}, pack["items"])
    planted = Planted(pairs, Path(inventory["folder"]), inventory["homes"])
    alike = [other["id"] for other in inventory["packs"] if other["name"] == pack["name"] and other["group"] == pack["group"]]
    numbers = {piece["hash"]: piece["id"] for piece in pack["pieces"]}
    expected: Dict[int, List[Expected]] = {}
    pieces = planted_pieces(pack["name"], pairs_of_pack(planted, pack["items"], pack["name"], alike.index(pack["id"]), len(alike)), planted)
    for piece, wanted in pieces:
        if piece.hash in numbers:
            expected.setdefault(numbers[piece.hash], []).append(wanted)
    return expected, pack["proof"] == proof_of(pieces)


def shown_pieces(pieces: Sequence[Piece], opened: Mapping[str, Mapping[str, str]] = {}) -> List[dict]:
    """Give the pieces of a pack as the inventory holds them, in an order and with numbers fixed by their hashes, each with every place that it shows."""
    unique = {piece.hash: piece for piece in pieces}
    ordered = sorted(unique.values(), key=lambda piece: text_hash(ORDER_SALT, piece.hash))
    return [{"id": number, **_lines_of(piece), "hash": piece.hash, "text": text, "places": [_lines_of(place) for place in piece.places], **({"opened": dict(opened[piece.hash])} if opened.get(piece.hash) else {})} for number, (piece, text) in enumerate(zip(ordered, texts_in_pack(ordered)), start=1)]


def _lines_of(place: Union[Piece, Place]) -> dict:
    """Give the path and the first and last line of a place, or of the place that names a piece."""
    return {"path": place.path, "first_line": place.first_line, "last_line": place.last_line}


def _open_breaks(evidence: Evidence, pack: str, piece: Piece, items: Sequence[dict], tier: str, opened: Mapping[str, str]) -> List[dict]:
    """Give the breaks of a piece that an earlier run kept for some items, as the inventory lists them: the pack, the item, the first place of the piece, and what the verdict says."""
    kept = [(item, one) for item in items for verdict in [evidence.store.verdict(piece.hash, item, tier, opened.get(item["id"], ""))] if verdict for one in kept_breaks(verdict)]
    return [{"pack": pack, "item": item["id"], **{field: item[field] for field in (NAME_FIELD, PRINCIPLE_FIELD) if field in item}, **_lines_of(piece), **one} for item, one in kept]


def packs_of(name: str, source: str, pieces: Sequence[Piece], items: Sequence[dict], planted: Planted, limit: int, first_number: int, opened: Mapping[str, Mapping[str, str]] = {}) -> List[dict]:
    """Split the pieces of one name into packs under the limit with their planted pieces, numbered from `first_number`."""
    planted_chars = 0 if name == EVERYTHING else sum(len(piece.text) for piece, _expected in planted_pieces(name, pairs_of_pack(planted, items, name, 0, 1), planted))
    parts = split_pieces(pieces, max(limit - planted_chars, 1))
    packs: List[dict] = []
    for position, part in enumerate(parts):
        added = planted_pieces(name, pairs_of_pack(planted, items, name, position, len(parts)), planted)
        shown = shown_pieces([*part, *(piece for piece, _expected in added)], opened)
        chars = sum(len(piece["text"]) for piece in shown)
        packs.append({"id": PACK_ID.format(name=name, number=first_number + position), "name": name, "group": source, "chars": chars, "proof": proof_of(added), "items": list(items), "pieces": shown})
    return packs


def make_inventory_of_packs(evidence: Evidence, items: Sequence[dict], sources: Mapping[str, Path], tier: str, names: Optional[Sequence[str]] = None, with_everything: bool = False) -> Tuple[dict, List[str]]:
    """Build the inventory of a run: the packs of the names given, or of every name but the full read, which is only added when asked for. A piece whose every item has a verdict is not handed out, and its kept breaks are listed as open. Gives a line for each item that names no pack and for each planted pair left out."""
    wanted = [name for name in PACK_NAMES if (names is None or name in names) and name != EVERYTHING]
    pairs, problems = read_planted_pairs(sources, items)
    planted = Planted(pairs, evidence.target.folder, module_homes(evidence.target))
    problems.extend(f"{item['id']}: {pack_of(item)} is no pack" for item in items if pack_of(item) not in PACK_NAMES)
    packs: List[dict] = []
    asked_ids: Set[str] = set()
    answered = 0
    live: Set[str] = set()
    still_open: List[dict] = []
    openings = Openings(evidence)
    opened: Dict[str, Dict[str, str]] = {}
    for name in sorted({pack_of(item) for item in items} & set(wanted), key=[pack_of(item) for item in items].index) + [EVERYTHING]:
        is_handed_out = name != EVERYTHING or with_everything
        pieces = gather(evidence, name, sources)
        groups: Dict[str, List[Piece]] = {}
        for piece in pieces:
            asked = items_of_pack(items, name, piece.source)
            found = opened.setdefault(piece.hash, {})
            found.update({item["id"]: openings.hash_of(piece, item[OPENS_FIELD]) for item in asked if item.get(OPENS_FIELD)})
            verdicts = {item["id"]: evidence.store.verdict(piece.hash, item, tier, found.get(item["id"], "")) for item in asked}
            if is_handed_out:
                asked_ids.update(verdicts)
            live.update(verdict_key(piece.hash, item, tier, found.get(item["id"], "")) for item in asked)
            if is_handed_out and not all(verdicts.values()):
                groups.setdefault(piece.source, []).append(piece)
                continue
            answered += is_handed_out and bool(asked)
            still_open.extend(_open_breaks(evidence, name, piece, asked, tier, found))
        number = 1
        for source, group in groups.items():
            asked = [item for item in items_of_pack(items, name, source) if any(evidence.store.verdict(piece.hash, item, tier, opened[piece.hash].get(item["id"], "")) is None for piece in group)]
            still_open.extend(one for piece in group for one in _open_breaks(evidence, name, piece, [item for item in items_of_pack(items, name, source) if item not in asked], tier, opened[piece.hash]))
            made = packs_of(name, source, group, asked, planted, evidence.limits.pack, number, opened)
            packs.extend(made)
            number += len(made)
    is_complete = names is None
    chosen = [item for item in items if with_everything or pack_of(item) in wanted]
    inventory = {
        "target": evidence.target.key,
        "folder": str(evidence.target.folder),
        "roots": evidence.roots,
        "homes": planted.homes,
        "tier": tier,
        "pack": evidence.limits.pack,
        "mark": evidence.limits.mark,
        "shown_piece": evidence.limits.shown_piece,
        "shown_problems": evidence.limits.shown_problems,
        "is_complete": is_complete,
        "sources": {key: str(folder) for key, folder in sources.items()},
        "packs": packs,
        "items_without_piece": [item["id"] for item in chosen if item["id"] not in asked_ids],
        "unproven": [item["id"] for item in chosen if not pairs[item["id"]]],
        "answered_pieces": answered,
        "open_breaks": still_open,
        "store": str(evidence.store.file),
        "live": sorted(live),
        "files": state_of_files(evidence) if is_complete else None,
    }
    return inventory, problems


def state_of_files(evidence: Evidence) -> Dict[str, List[str]]:
    """Give the state of each file of the target's code: the hash of each of its functions."""
    return {file.label: [unit.hash for unit in file.functions] for file in evidence.index.files.values() if evidence.is_own(file)}


def write_packs(inventory: Mapping[str, Any], folder: Path) -> List[Path]:
    """Write each pack of an inventory as the file that a reader gets, and give the files."""
    files = []
    for pack in inventory["packs"]:
        file = Path(folder) / f"{pack['id']}{PACK_FILE_SUFFIX}"
        write_whole(file, pack_text(pack["items"], pack["pieces"], inventory["mark"], inventory["roots"]))
        files.append(file)
    return files
