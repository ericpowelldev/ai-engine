"""The form of the planted pieces of an audit: the file `audit/planted.json` of a module, a list of invented pairs that prove the module's judged items. One piece of a pair breaks what the item asks for, and the other keeps it.

Each piece may begin with a line that says its place, `--- <path>, lines <first> to <last> ---`, which then stands in for the path of the pair. A piece of several places has such a line above each.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.forms.audit_folder import AUDIT_FOLDER, entries_in_form, read_audit_file
from lib.forms.handed import text_fields_problem
from lib.names.names import stays_inside

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_PLANTED_FILE = AUDIT_FOLDER / "planted.json"
PLANTED_NAME = "planted pair"
ITEM_FIELD = "item"
PATH_FIELD = "path"
BREAKS_FIELD = "breaks"
KEEPS_FIELD = "keeps"
PLANTED_FIELDS = (ITEM_FIELD, PATH_FIELD, BREAKS_FIELD, KEEPS_FIELD)
PLACE_LINE = re.compile(r"^--- (?P<path>\S.*), lines (?P<first>\d+) to (?P<last>\d+) ---$", re.MULTILINE)

# HELPERS ---------------------------------------------------------------- #


def begins_with_a_place(text: str) -> bool:
    """Tell whether a text begins with a line that says its place."""
    return PLACE_LINE.match(text.lstrip("\n")) is not None


def _places_problem(field: str, text: str) -> Optional[str]:
    """Return what is wrong with the lines of a planted text that say its places, or None, as for a text without one."""
    if not begins_with_a_place(text):
        return None
    texts = PLACE_LINE.split(text)[PLACE_LINE.groups + 1 :: PLACE_LINE.groups + 1]
    for line, shown in zip(PLACE_LINE.finditer(text), texts):
        if not stays_inside(line["path"]):
            return f"the value's {field} has a place that leaves the audited folder"
        if not 1 <= int(line["first"]) <= int(line["last"]):
            return f"the value's {field} has a place whose lines do not run on"
        if not shown.strip():
            return f"the value's {field} has a place with no text"
    return None

# CORE - PLANTED PIECES ---------------------------------------------------------------- #


def planted_problem(value: Any) -> Optional[str]:
    """Return what is wrong with one planted pair, or None. Its two pieces differ, and its path and each place that a piece says are inside the audited folder."""
    problem = text_fields_problem(value, PLANTED_FIELDS)
    if problem:
        return problem
    if not stays_inside(value[PATH_FIELD]):
        return f"the value's {PATH_FIELD} leaves the audited folder"
    if value[BREAKS_FIELD].strip() == value[KEEPS_FIELD].strip():
        return f"the value's {BREAKS_FIELD} and {KEEPS_FIELD} are one text"
    return _places_problem(BREAKS_FIELD, value[BREAKS_FIELD]) or _places_problem(KEEPS_FIELD, value[KEEPS_FIELD])


def planted_of(value: Any) -> Tuple[List[dict], List[str]]:
    """Give the planted pairs of a list that are in the form, each with only its fields, and one problem for each that is not or for a value that is no list."""
    return entries_in_form(value, PLANTED_NAME, PLANTED_FIELDS, planted_problem)


def read_planted(module_folder: Path) -> Tuple[List[dict], List[str]]:
    """Read the planted pairs of a module, giving none and no problem when it has no planted file."""
    return read_audit_file(module_folder, AUDIT_PLANTED_FILE, planted_of)
