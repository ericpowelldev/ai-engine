"""Validator of the content-type `activities`: reads one activity document and returns one entry per valid rule and gotcha."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document
from lib.documents.routing import filetype_problem, wiring_problem

# CONSTANTS ---------------------------------------------------------------- #

KIND_RULE = "rule"
KIND_GOTCHA = "gotcha"

# The always-on activity that goes to every brand. Any other always-on activity is named for the one brand it goes to.
EVERY_BRAND_ACTIVITY = "global"

WIRING_LISTS = ("agent_roles", "agent_brands", "platforms")
ADDED_DATE_FIELD = "date"
CONFIRMED_DATE_FIELD = "confirmed"

# Per kind: the list in the document, the required text fields, and the optional fields.
KINDS = {
    KIND_RULE: {
        "list": "rules",
        "required": ("statement",),
        "optional": ("parts", "why", "prefer", "avoid", "wiring", "metadata"),
    },
    KIND_GOTCHA: {
        "list": "gotchas",
        "required": ("trap", "cause", "do"),
        "optional": ("prefer", "avoid", "wiring", "metadata"),
    },
}

# HELPERS ---------------------------------------------------------------- #


def _limit(group: dict, key: str) -> Optional[int]:
    """Return a limit of a group, or None when it is missing or no whole number: such a limit means none."""
    value = group.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _over(group: dict, key: str, size: int) -> bool:
    """Tell whether a size is over the limit under a key."""
    limit = _limit(group, key)
    return limit is not None and size > limit


def _is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def _limits_group(limits: dict, key: str) -> dict:
    """Give one group of the limits, empty when it is missing or no object."""
    group = limits.get(key)
    return group if isinstance(group, dict) else {}


def _text_problem(entry: dict, field: str, group: dict) -> Optional[str]:
    """Return what is wrong with one text field of an entry, or None."""
    if not _is_text(entry.get(field)):
        return f"{field} must be a text with something in it"
    if _over(group, f"{field}_chars", len(entry[field])):
        return f"{field} is over the limit of {field}_chars"
    return None


def _parts_problem(parts: Any, group: dict) -> Optional[str]:
    """Return what is wrong with the parts of a rule, or None."""
    if not isinstance(parts, list):
        return "parts must be a list"
    if _over(group, "max_parts", len(parts)):
        return "parts are over the limit of max_parts"
    for part in parts:
        if not isinstance(part, dict) or not _is_text(part.get("label")) or not _is_text(part.get("text")):
            return "each part needs a label and a text"
        if _over(group, "part_chars", len(part["text"])):
            return "a part is over the limit of part_chars"
    return None


def _example_problem(name: str, example: Any, group: dict) -> Optional[str]:
    """Return what is wrong with a `prefer` or an `avoid`, or None."""
    if not isinstance(example, dict) or not _is_text(example.get("type")):
        return f"{name} needs a type"
    lines = example.get("lines")
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        return f"{name} lines must be a list of text"
    if _over(group, "example_lines", len(lines)):
        return f"{name} is over the limit of example_lines"
    if _over(group, "example_chars", len("\n".join(lines))):
        return f"{name} is over the limit of example_chars"
    return None


def _read_date(value: Any) -> Optional[datetime.date]:
    """Read a date written as year-month-day, or give None."""
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _metadata_problem(metadata: Any) -> Optional[str]:
    """Return what is wrong with the metadata of an entry, or None. A `confirmed` date must be readable and not earlier than a readable `date`."""
    if not isinstance(metadata, dict):
        return "metadata must be an object"
    if CONFIRMED_DATE_FIELD not in metadata:
        return None
    confirmed = _read_date(metadata[CONFIRMED_DATE_FIELD])
    if confirmed is None:
        return f"metadata {CONFIRMED_DATE_FIELD} must be a date written as year-month-day"
    added = _read_date(metadata.get(ADDED_DATE_FIELD))
    if added is not None and confirmed < added:
        return f"metadata {CONFIRMED_DATE_FIELD} is earlier than metadata {ADDED_DATE_FIELD}"
    return None


def _size(entry: dict) -> int:
    """Count the characters of the text an entry delivers, its name aside."""
    total = sum(len(value) for value in entry.values() if isinstance(value, str))
    total += sum(len(part["label"]) + len(part["text"]) for part in entry.get("parts", []))
    total += sum(len("\n".join(entry[key]["lines"])) for key in ("prefer", "avoid") if key in entry)
    return total - len(entry["name"])


def _optional_problem(entry: dict, group: dict) -> Optional[str]:
    """Return the first thing wrong with the optional fields of an entry, or None."""
    if "why" in entry:
        problem = _text_problem(entry, "why", group)
        if problem:
            return problem
    if "parts" in entry:
        problem = _parts_problem(entry["parts"], group)
        if problem:
            return problem
    for name in ("prefer", "avoid"):
        if name in entry:
            problem = _example_problem(name, entry[name], group)
            if problem:
                return problem
    if "wiring" in entry:
        problem = wiring_problem(entry["wiring"], WIRING_LISTS)
        if problem:
            return problem
    if "metadata" in entry:
        return _metadata_problem(entry["metadata"])
    return None


def _entry_problem(kind: str, entry: dict, group: dict) -> Optional[str]:
    """Return the first thing wrong with a rule or a gotcha, or None."""
    for field in KINDS[kind]["required"]:
        problem = _text_problem(entry, field, group)
        if problem:
            return problem
    problem = _optional_problem(entry, group)
    if problem:
        return problem
    if _over(group, "entry_chars", _size(entry)):
        return "the entry is over the limit of entry_chars"
    return None


def _activity_fields(document: dict) -> dict:
    """Build the `activity` field that each entry of a document carries."""
    return {
        "name": document["name"],
        "load_when": document.get("load_when", ""),
        "filetypes": list(document.get("filetypes", [])),
        "always_on": document.get("always_on") is True,
    }


def _entry_fields(kind: str, entry: dict, activity: dict) -> dict:
    """Build the fields of one entry: its kind, its activity, and its own fields. An always-on activity named for a brand goes to that brand only."""
    shape = KINDS[kind]
    fields = {"kind": kind, "activity": activity}
    for key in shape["required"] + shape["optional"]:
        if key in entry:
            fields[key] = entry[key]
    if activity["always_on"] and activity["name"] != EVERY_BRAND_ACTIVITY:
        wiring = dict(fields.get("wiring", {}))
        wiring["agent_brands"] = [activity["name"]]
        fields["wiring"] = wiring
    return fields


def _filetypes_problem(document: dict) -> Optional[str]:
    """Return what is wrong with the file patterns of an activity, or None."""
    filetypes = document.get("filetypes", [])
    if not isinstance(filetypes, list) or not all(_is_text(item) for item in filetypes):
        return "filetypes must be a list of text"
    for item in filetypes:
        problem = filetype_problem(item)
        if problem:
            return problem
    return None


def _document_problem(document: Any, file_name: str) -> Optional[str]:
    """Return what is wrong with the activity itself, or None."""
    if not isinstance(document, dict):
        return "the document must be an object"
    if not _is_text(document.get("name")):
        return "name is missing"
    if document["name"] != Path(file_name).stem:
        return f"name {document['name']} differs from the name of its file"
    if "always_on" in document and not isinstance(document["always_on"], bool):
        return "always_on must be true or false"
    if document.get("always_on") is not True and not _is_text(document.get("load_when")):
        return "load_when is missing"
    if "load_when" in document and not isinstance(document["load_when"], str):
        return "load_when must be a text"
    problem = _filetypes_problem(document)
    if problem:
        return problem
    for shape in KINDS.values():
        if not isinstance(document.get(shape["list"], []), list):
            return f"{shape['list']} must be a list"
    return None


def _load_when_problem(document: dict, limits: dict) -> Optional[str]:
    """Return the problem of a `load_when` over its limit, or None. The activity stays."""
    if _over(_limits_group(limits, "activity"), "load_when_chars", len(document.get("load_when", ""))):
        return "load_when is over the limit of load_when_chars"
    return None


def _kind_entries(kind: str, document: dict, activity: dict, group: dict, taken: set) -> Tuple[List[dict], List[str]]:
    """Give the valid entries of one kind of a document, and one problem for each entry left out, adding each name kept to the names taken in the activity."""
    entries: List[dict] = []
    problems: List[str] = []
    for index, entry in enumerate(document.get(KINDS[kind]["list"], [])):
        name = entry.get("name") if isinstance(entry, dict) else None
        label = f"{kind} {name}" if _is_text(name) else f"{kind} at position {index + 1}"
        found = None if _is_text(name) else "name is missing"
        found = found or ("the name is used twice in the activity" if name in taken else None)
        found = found or _entry_problem(kind, entry, group)
        if found:
            problems.append(f"{label}: {found}")
            continue
        taken.add(name)
        entries.append({"name": name, "fields": _entry_fields(kind, entry, activity)})
    return entries, problems


# CORE - ACTIVITY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of one activity document and the problems found. An entry with a problem is left out and the others stay, and a `load_when` over its limit is reported and stays."""
    path = Path(path)
    limits = limits if isinstance(limits, dict) else {}
    document, problem = read_json_document(path)
    problem = problem or _document_problem(document, path.name)
    if problem:
        return [], [problem]
    activity = _activity_fields(document)
    entries: List[dict] = []
    problems: List[str] = [item for item in [_load_when_problem(document, limits)] if item]
    taken: set = set()
    for kind in KINDS:
        found, kind_problems = _kind_entries(kind, document, activity, _limits_group(limits, kind), taken)
        entries += found
        problems += kind_problems
    return entries, problems
