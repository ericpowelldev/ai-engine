"""Validator of the content-type `activities`: reads one activity document and returns one entry per valid rule and gotcha."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document
from lib.documents.metadata import METADATA_FIELD, metadata_problem
from lib.documents.routing import FILETYPES_KEY, ROUTING_LISTS, WIRING_KEY, count_limit, filetypes_problem, wiring_problem
from lib.forms.handed import is_text
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

KIND_RULE = "rule"
KIND_GOTCHA = "gotcha"

# The always-on activity that goes to every brand. Any other always-on activity is named for the one brand it goes to.
EVERY_BRAND_ACTIVITY = "global"

# Per kind: the list in the document, the texts that an entry says, in the order shown, and those of them that it needs.
KINDS = {
    KIND_RULE: {
        "list": "rules",
        "texts": ("when", "do", "never", "except", "why"),
        "required": ("do",),
    },
    KIND_GOTCHA: {
        "list": "gotchas",
        "texts": ("trap", "cause", "do"),
        "required": ("trap", "cause", "do"),
    },
}
# The mark of an entry that only shows the form.
EXAMPLE_MARK = "example"
# The fields that an entry of either kind may have beside its texts.
COMMON_FIELDS = ("name", WIRING_KEY, METADATA_FIELD, EXAMPLE_MARK)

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


def _texts_of(kind: str, entry: dict) -> List[Tuple[str, str]]:
    """Give the name and the text of each text that an entry says, in the order shown."""
    return [(name, entry[name]) for name in KINDS[kind]["texts"] if isinstance(entry.get(name), str)]


def _cap_warnings(kind: str, entry: Any, group: dict, cut_percent: Optional[int]) -> List[str]:
    """List the warnings of a rule or a gotcha over its caps: those of each text, then the one of all its texts together, its name aside."""
    if not isinstance(entry, dict):
        return []
    texts = _texts_of(kind, entry)
    found = [soft_cap_warning(name, len(text), count_limit(group, name), cut_percent) for name, text in texts]
    found.append(soft_cap_warning("the entry", sum(len(text) for _name, text in texts), count_limit(group, "entry"), cut_percent))
    return [warning for warning in found if warning]


def _left_out_fields(kind: str, entry: Any) -> List[str]:
    """Give the problems of what an entry says outside its texts, which nobody receives: in fields that its kind does not have, and in the mark of an example."""
    if not isinstance(entry, dict):
        return []
    unknown = [str(field) for field in entry if field not in KINDS[kind]["texts"] + COMMON_FIELDS]
    found = [f"a {kind} has no field {', '.join(unknown)}, so what it says is left out"] if unknown else []
    if not isinstance(entry.get(EXAMPLE_MARK, True), bool):
        found.append(f"{EXAMPLE_MARK} must be true or false, so what it says is left out: an example goes inside do")
    return found


def _entry_problem(kind: str, entry: dict) -> Optional[str]:
    """Return the first thing wrong with the form of a rule or a gotcha, or None."""
    for field in KINDS[kind]["texts"]:
        problem = _text_problem(entry, field) if field in entry or field in KINDS[kind]["required"] else None
        if problem:
            return problem
    return wiring_problem(entry[WIRING_KEY], ROUTING_LISTS) if WIRING_KEY in entry else None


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
    fields = {"kind": kind, "activity": activity}
    for key in (*KINDS[kind]["texts"], WIRING_KEY):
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
    warning = soft_cap_warning("load_when", len(text), count_limit(limits, "load_when"), cut_percent_in(limits))
    return [warning] if warning else []


def _kind_entries(kind: str, document: dict, activity: dict, group: dict, cut_percent: Optional[int], taken: set) -> Tuple[List[dict], List[str]]:
    """Give the valid entries of one kind of a document, and the problems found, adding each name kept to the names taken in the activity. A cap, an unknown field, or a problem of the metadata alone leaves the entry in."""
    entries: List[dict] = []
    problems: List[str] = []
    for index, entry in enumerate(document.get(KINDS[kind]["list"], [])):
        name = entry.get("name") if isinstance(entry, dict) else None
        label = f"{kind} {name}" if is_text(name) else f"{kind} at position {index + 1}"
        found = None if is_text(name) else "name is missing"
        found = found or ("the name is used twice in the activity" if name in taken else None)
        found = found or _entry_problem(kind, entry)
        warnings = [f"{label}: {warning}" for warning in _left_out_fields(kind, entry) + _cap_warnings(kind, entry, group, cut_percent)]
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
    """Return the entries of one activity document and the problems found. An entry with a fault in its form is left out and the others stay. A cap, an unknown field, and a problem of the metadata are reported, and the entry stays."""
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
