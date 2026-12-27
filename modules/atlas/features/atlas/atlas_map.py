"""The map of records of an atlas: where each type of record is stored, in the atlas or outside it."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path
from typing import Dict, List, Optional, Tuple

# CONSTANTS ---------------------------------------------------------------- #

STORE_LOCAL = "local"
STORE_OUTSIDE = "outside"
TASKS_TYPE = "tasks"
LOG_TYPE = "log"
HANDOFF_TYPE = "handoff"
# The keys an entry stored outside must state, each a text with something in it.
OUTSIDE_KEYS = ("where", "form")

# CORE - MAP ---------------------------------------------------------------- #


def records_of(raw: object) -> Dict[str, dict]:
    """Give the entries of a map that are objects, by type, leaving out anything else."""
    if not isinstance(raw, dict):
        return {}
    return {name: dict(entry) for name, entry in raw.items() if isinstance(entry, dict)}


def local_path_of(folder: Path, records: Dict[str, dict], type_name: str) -> Optional[Path]:
    """Give where a local type of record sits in an atlas, or None for a type that is not local, not in the map, or whose path leaves the atlas."""
    entry = records.get(type_name)
    if not entry or entry.get("store") != STORE_LOCAL or not isinstance(entry.get("path"), str) or not entry["path"]:
        return None
    root = Path(folder).resolve()
    path = (root / entry["path"]).resolve()
    return path if root in path.parents or path == root else None


def outside_types(records: Dict[str, dict]) -> List[Tuple[str, dict]]:
    """List the types of record that the map stores outside, in the map's order."""
    return [(name, entry) for name, entry in records.items() if entry.get("store") == STORE_OUTSIDE]


def entry_problems(folder: Path, records: Dict[str, dict]) -> List[str]:
    """List what is wrong with each entry of the map, leaving the check of a tooling to its caller."""
    problems = []
    for name, entry in records.items():
        store = entry.get("store")
        if store == STORE_LOCAL:
            if local_path_of(folder, records, name) is None:
                problems.append(f"the type {name} is local, and its path is missing or leaves the atlas")
        elif store == STORE_OUTSIDE:
            for key in OUTSIDE_KEYS:
                if not isinstance(entry.get(key), str) or not entry[key].strip():
                    problems.append(f"the type {name} is outside, and its {key} is missing")
        else:
            problems.append(f"the type {name} has a store that is neither {STORE_LOCAL} nor {STORE_OUTSIDE}")
    return problems
