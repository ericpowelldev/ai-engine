"""The verdicts of earlier audits of a target, and the state of its files at the last run of every pack that passed. Each target has one JSON file in this module's data folder of the profile, which is written whole, and another for each file of items that a run was given.

The file is `{"verdicts": {<key>: <verdict>}, "files": {<path>: [<hash of a function>, ...]}}`, with `files` as null until a run of every pack passed. A file that cannot be read as an object is moved aside, beside itself, and a verdict that is not in the form is left out, which makes the state of the files null. A key is made of the piece, the item with its question and its evidence, the tier that judged, and, for an item with `opens`, the hash of what its reader opens, so that a change of any of them asks again. A verdict is `{"piece", "pack", "path", "item", "tier", "verdict": "holds" or "breaks", "breaks": [...]}`, and each break is `{"path", "quote", "reason", "second": "kept" or "dropped", "second_reason"}`.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import count
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set

from lib.files.files import once_closed, read_json_object_or_problem, render_json_object, write_whole
from lib.files.lock_folder import acquire_lock, release_lock
from lib.names.names import path_key

from .evidence.pieces import text_hash
from .evidence.ledgers import KEPT

# TYPES ---------------------------------------------------------------- #


@dataclass
class VerdictStore:
    """What is kept of a target: its verdicts by key, and the state of its files, or None before a run of every pack passed. A file that could not be read as an object has the place that it was moved to."""

    file: Path
    verdicts: Dict[str, dict] = field(default_factory=dict)
    files: Optional[Dict[str, List[str]]] = None
    set_aside: Optional[Path] = None

    def verdict(self, piece: str, item: Mapping[str, str], tier: str, opened: str = "") -> Optional[dict]:
        """Give the verdict kept for a piece by its hash and an item, or None."""
        return self.verdicts.get(verdict_key(piece, item, tier, opened))

    @property
    def known_pieces(self) -> Set[str]:
        """The hashes of the pieces that have a verdict."""
        return {verdict["piece"] for verdict in self.verdicts.values()}

    def is_changed(self, path: str, unit: str) -> bool:
        """Tell whether a function of a file, by its hash, differs from the state recorded. Without a state nothing counts as changed here."""
        return self.files is not None and unit not in self.files.get(path, ())


# CONSTANTS ---------------------------------------------------------------- #

STORE_FOLDER = "verdicts"
STORE_SUFFIX = ".json"
SET_ASIDE_NAME = "{stem}.unreadable-{number}{suffix}"
LOCK_SUFFIX = ".lock"
LOCK_WAIT_SECONDS = 30
STALE_LOCK_SECONDS = 60
VERDICTS_FIELD = "verdicts"
FILES_FIELD = "files"
HOLDS = "holds"
BREAKS = "breaks"
VERDICT_FIELDS = ("piece", "pack", "path", "item", "tier", "verdict", BREAKS)

# HELPERS ---------------------------------------------------------------- #


def verdict_key(piece: str, item: Mapping[str, str], tier: str, opened: str = "") -> str:
    """Give the key of a verdict: the piece's hash, the item with its question and its evidence, the tier that judges, and for an item whose reader opens more than the piece, the hash of that."""
    return text_hash(piece, item["id"], item["question"], item["evidence"], tier, *([opened] if opened else []))


def store_file(data_folder: Path, target_folder: Path, items_file: Optional[Path] = None) -> Path:
    """Give the file that keeps the verdicts of a target on the items that judge it, or on those of a file of items."""
    name = path_key(target_folder) if items_file is None else f"{path_key(target_folder)}-{text_hash(str(Path(items_file).resolve()))}"
    return Path(data_folder) / STORE_FOLDER / f"{name}{STORE_SUFFIX}"


def _is_verdict(value: Any) -> bool:
    """Tell whether a kept value has the fields of a verdict."""
    return isinstance(value, dict) and all(name in value for name in VERDICT_FIELDS) and isinstance(value[BREAKS], list)


def _move_aside(file: Path) -> Optional[Path]:
    """Move a file to a free name beside it, and give that name, or None when the file is gone by then."""
    names = (file.with_name(SET_ASIDE_NAME.format(stem=file.stem, number=number, suffix=file.suffix)) for number in count(1))
    aside = next(name for name in names if not name.exists())
    try:
        once_closed(lambda: file.rename(aside))
    except FileNotFoundError:
        return None
    return aside


def set_aside_line(aside: Path) -> str:
    """Say that a store could not be read, and where it was moved."""
    return f"the kept verdicts could not be read and were moved to {aside}, so none of them counts"


# CORE - VERDICT STORE ---------------------------------------------------------------- #


def read_store(file: Path) -> VerdictStore:
    """Read what is kept of a target, or give an empty store when there is no file. A file that cannot be read as an object is moved aside. A verdict that is not in the form is left out, and then no state of the files counts."""
    file = Path(file)
    if not file.is_file():
        return VerdictStore(file)
    data = read_json_object_or_problem(file)[0]
    if data is None:
        return VerdictStore(file, set_aside=_move_aside(file))
    verdicts, files = data.get(VERDICTS_FIELD), data.get(FILES_FIELD)
    kept = {key: value for key, value in verdicts.items() if _is_verdict(value)} if isinstance(verdicts, dict) else {}
    is_whole = isinstance(verdicts, dict) and len(kept) == len(verdicts)
    is_state = isinstance(files, dict) and all(isinstance(hashes, list) for hashes in files.values())
    return VerdictStore(file, kept, files if is_whole and is_state else None)


def write_store(store: VerdictStore) -> None:
    """Write what is kept of a target in place of its file."""
    write_whole(store.file, render_json_object({VERDICTS_FIELD: store.verdicts, FILES_FIELD: store.files}))


def new_verdict(piece: Mapping[str, Any], pack: str, item: Mapping[str, str], tier: str, breaks: Iterable[Mapping[str, str]]) -> Dict[str, dict]:
    """Give the verdict on a piece of an inventory for one item, by its key: it holds without a break."""
    stated = [dict(one) for one in breaks]
    verdict = {"piece": piece["hash"], "pack": pack, "path": piece["path"], "item": item["id"], "tier": tier, "verdict": BREAKS if stated else HOLDS, BREAKS: stated}
    return {verdict_key(piece["hash"], item, tier, piece.get("opened", {}).get(item["id"], "")): verdict}


def keep_run(store: VerdictStore, judged: Mapping[str, dict], live: Iterable[str], files: Optional[Dict[str, List[str]]]) -> None:
    """Keep the verdicts of a run that passed. A run of every pack gives the state of the files, and then each verdict whose key is neither new nor live is removed."""
    store.verdicts.update(judged)
    if files is not None:
        wanted = {*live, *judged}
        store.verdicts = {key: verdict for key, verdict in store.verdicts.items() if key in wanted}
        store.files = dict(files)
    write_store(store)


def kept_breaks(verdict: Mapping[str, Any]) -> List[dict]:
    """List the breaks of a verdict that the second reader kept."""
    return [one for one in verdict[BREAKS] if isinstance(one, dict) and one.get("second") == KEPT]


def keep_in_file(file: Path, judged: Mapping[str, dict], live: Iterable[str], files: Optional[Dict[str, List[str]]]) -> Optional[Path]:
    """Keep the verdicts of a run in the store of a file, reading and writing it under its lock, so that runs at once lose none. Gives where a store that could not be read was moved, and then keeps no state of the files. Raises TimeoutError when the lock cannot be had."""
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    lock = file.with_name(f"{file.name}{LOCK_SUFFIX}")
    if not acquire_lock(lock, LOCK_WAIT_SECONDS, STALE_LOCK_SECONDS):
        raise TimeoutError(f"the kept verdicts are locked by another run: {lock}")
    try:
        store = read_store(file)
        keep_run(store, judged, live, None if store.set_aside else files)
        return store.set_aside
    finally:
        release_lock(lock)
