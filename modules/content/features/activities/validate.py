"""Validator of the content-type `activities`: reads one activity document and returns one entry per valid rule and gotcha."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document
from lib.documents.metadata import metadata_problem
from lib.documents.routing import FILETYPES_KEY, ROUTING_LISTS, WIRING_KEY, count_limit, filetypes_problem, wiring_problem
from lib.forms.handed import is_text
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

KIND_RULE = "rule"
KIND_GOTCHA = "gotcha"

# The always-on activity that goes to every brand. Any other always-on activity is named for the one brand it goes to.
EVERY_BRAND_ACTIVITY = "global"

# The groups of the content-type's limits, each an object of caps: the activity's own, and one per kind of entry.
LIMIT_GROUPS = ("activity", KIND_RULE, KIND_GOTCHA)


# Per kind: the list in the document, the required text fields, and the optional fields.
KINDS = {
    KIND_RULE: {
        "list": "rules",
        "required": ("statement",),
        "optional": ("parts", "why", "prefer", "avoid", WIRING_KEY),
    },
    KIND_GOTCHA: {
        "list": "gotchas",
        "required": ("trap", "cause", "do"),
        "optional": ("prefer", "avoid", WIRING_KEY),
    },
}

# HELPERS ---------------------------------------------------------------- #


def _limits_group(limits: dict, key: str) -> dict:
    """Give one group of the limits, empty when it is missing or no object."""
    group = limits.get(key)
    return group if isinstance(group, dict) else {}


def _text_problem(entry: dict, field: str) -> Optional[str]:
    """Return what is wrong with one text field of an entry, or None."""
    if not is_text(entry.get(field)):
        return f"{field} must be a text with something in it"
    return None


def _is_part(part: Any) -> bool:
    """Tell whether a part has a label and a text."""
    return isinstance(part, dict) and is_text(part.get("label")) and is_text(part.get("text"))


def _is_lines(lines: Any) -> bool:
    """Tell whether the lines of an example are a list of text."""
    return isinstance(lines, list) and all(isinstance(line, str) for line in lines)


def _parts_problem(parts: Any) -> Optional[str]:
    """Return what is wrong with the parts of a rule, or None."""
    if not isinstance(parts, list):
        return "parts must be a list"
    if not all(_is_part(part) for part in parts):
        return "each part needs a label and a text"
    return None


def _example_problem(name: str, example: Any) -> Optional[str]:
    """Return what is wrong with a `prefer` or an `avoid`, or None."""
    if not isinstance(example, dict) or not is_text(example.get("type")):
        return f"{name} needs a type"
    if not _is_lines(example.get("lines")):
        return f"{name} lines must be a list of text"
    return None


def _parts_of(entry: dict) -> List[dict]:
    """Give the parts of an entry that have a label and a text."""
    parts = entry.get("parts")
    return [part for part in parts if _is_part(part)] if isinstance(parts, list) else []


def _examples_of(entry: dict) -> List[Tuple[str, List[str]]]:
    """Give the name and the lines of each `prefer` or `avoid` of an entry whose lines are a list of text."""
    examples = ((name, entry.get(name)) for name in ("prefer", "avoid"))
    return [(name, example["lines"]) for name, example in examples if isinstance(example, dict) and _is_lines(example.get("lines"))]


def _size(entry: dict) -> int:
    """Count the characters of the text an entry delivers, its name aside."""
    total = sum(len(value) for key, value in entry.items() if key != "name" and isinstance(value, str))
    total += sum(len(part["label"]) + len(part["text"]) for part in _parts_of(entry))
    total += sum(len("\n".join(lines)) for _name, lines in _examples_of(entry))
    return total


def _field_warnings(kind: str, entry: dict, group: dict, cut_percent: Optional[int]) -> List[Optional[str]]:
    """Give the warning, or None, for each text field of an entry."""
    fields = KINDS[kind]["required"] + ("why",)
    return [soft_cap_warning(field, len(entry[field]), count_limit(group, f"{field}_chars"), cut_percent) for field in fields if isinstance(entry.get(field), str)]


def _part_warnings(entry: dict, group: dict, cut_percent: Optional[int]) -> List[Optional[str]]:
    """Give the warnings, or None, for the number of parts of a rule and the text of each."""
    parts = entry.get("parts")
    count = len(parts) if isinstance(parts, list) else 0
    found = [soft_cap_warning("parts", count, count_limit(group, "max_parts"), cut_percent, unit="parts")]
    return found + [soft_cap_warning(f"the text of part {part['label']}", len(part["text"]), count_limit(group, "part_chars"), cut_percent) for part in _parts_of(entry)]


def _example_warnings(entry: dict, group: dict, cut_percent: Optional[int]) -> List[Optional[str]]:
    """Give the warnings, or None, for the lines and the characters of each example."""
    found: List[Optional[str]] = []
    for name, lines in _examples_of(entry):
        found.append(soft_cap_warning(name, len(lines), count_limit(group, "example_lines"), cut_percent, unit="lines"))
        found.append(soft_cap_warning(name, len("\n".join(lines)), count_limit(group, "example_chars"), cut_percent))
    return found


def _cap_warnings(kind: str, entry: Any, group: dict, cut_percent: Optional[int]) -> List[str]:
    """List the warnings of a rule or a gotcha over its caps, measuring only what has a usable form."""
    if not isinstance(entry, dict):
        return []
    found = _field_warnings(kind, entry, group, cut_percent) + _part_warnings(entry, group, cut_percent) + _example_warnings(entry, group, cut_percent)
    found.append(soft_cap_warning("the entry", _size(entry), count_limit(group, "entry_chars"), cut_percent))
    return [warning for warning in found if warning]


def _optional_problem(entry: dict) -> Optional[str]:
    """Return the first thing wrong with the optional fields of an entry, or None."""
    if "why" in entry:
        problem = _text_problem(entry, "why")
        if problem:
            return problem
    if "parts" in entry:
        problem = _parts_problem(entry["parts"])
        if problem:
            return problem
    for name in ("prefer", "avoid"):
        if name in entry:
            problem = _example_problem(name, entry[name])
            if problem:
                return problem
    if WIRING_KEY in entry:
        return wiring_problem(entry[WIRING_KEY], ROUTING_LISTS)
    return None


def _entry_problem(kind: str, entry: dict) -> Optional[str]:
    """Return the first thing wrong with the form of a rule or a gotcha, or None."""
    for field in KINDS[kind]["required"]:
        problem = _text_problem(entry, field)
        if problem:
            return problem
    return _optional_problem(entry)


def _activity_fields(document: dict) -> dict:
    """Build the `activity` field that each entry of a document carries."""
    return {
        "name": document["name"],
        "load_when": document.get("load_when", ""),
        FILETYPES_KEY: list(document.get(FILETYPES_KEY, [])),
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
        wiring = dict(fields.get(WIRING_KEY, {}))
        wiring["agent_brands"] = [activity["name"]]
        fields[WIRING_KEY] = wiring
    return fields


def _document_problem(document: Any, file_name: str) -> Optional[str]:
    """Return what is wrong with the activity itself, or None."""
    if not isinstance(document, dict):
        return "the document must be an object"
    if not is_text(document.get("name")):
        return "name is missing"
    if document["name"] != Path(file_name).stem:
        return f"name {document['name']} differs from the name of its file"
    if "always_on" in document and not isinstance(document["always_on"], bool):
        return "always_on must be true or false"
    if document.get("always_on") is not True and not is_text(document.get("load_when")):
        return "load_when is missing"
    if "load_when" in document and not isinstance(document["load_when"], str):
        return "load_when must be a text"
    problem = filetypes_problem(document.get(FILETYPES_KEY, []))
    if problem:
        return problem
    for shape in KINDS.values():
        if not isinstance(document.get(shape["list"], []), list):
            return f"{shape['list']} must be a list"
    return None


def _load_when_warnings(document: Any, limits: dict) -> List[str]:
    """List the warning of a `load_when` over its cap."""
    text = document.get("load_when") if isinstance(document, dict) else None
    if not isinstance(text, str):
        return []
    warning = soft_cap_warning("load_when", len(text), count_limit(_limits_group(limits, "activity"), "load_when_chars"), cut_percent_in(limits))
    return [warning] if warning else []


def _kind_entries(kind: str, document: dict, activity: dict, group: dict, cut_percent: Optional[int], taken: set) -> Tuple[List[dict], List[str]]:
    """Give the valid entries of one kind of a document, and the problems found, adding each name kept to the names taken in the activity. A cap or a problem of the metadata alone leaves the entry in."""
    entries: List[dict] = []
    problems: List[str] = []
    for index, entry in enumerate(document.get(KINDS[kind]["list"], [])):
        name = entry.get("name") if isinstance(entry, dict) else None
        label = f"{kind} {name}" if is_text(name) else f"{kind} at position {index + 1}"
        found = None if is_text(name) else "name is missing"
        found = found or ("the name is used twice in the activity" if name in taken else None)
        found = found or _entry_problem(kind, entry)
        warnings = [f"{label}: {warning}" for warning in _cap_warnings(kind, entry, group, cut_percent)]
        if found:
            problems += [f"{label}: {found}", *warnings]
            continue
        problems += warnings
        found = metadata_problem(entry)
        if found:
            problems.append(f"{label}: {found}")
        taken.add(name)
        entries.append({"name": name, "fields": _entry_fields(kind, entry, activity)})
    return entries, problems


# CORE - ACTIVITY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of one activity document and the problems found. An entry with a fault in its form is left out and the others stay. A cap and a problem of the metadata are reported, and the entry stays."""
    path = Path(path)
    limits = limits if isinstance(limits, dict) else {}
    document, problem = read_json_document(path)
    problem = problem or _document_problem(document, path.name)
    if problem:
        return [], [problem, *_load_when_warnings(document, limits)]
    activity = _activity_fields(document)
    entries: List[dict] = []
    problems = _load_when_warnings(document, limits)
    taken: set = set()
    for kind in KINDS:
        found, kind_problems = _kind_entries(kind, document, activity, _limits_group(limits, kind), cut_percent_in(limits), taken)
        entries += found
        problems += kind_problems
    return entries, problems
