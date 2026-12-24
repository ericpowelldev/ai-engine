"""Validator of the content-type `checks`: reads the item of one check and returns its entry."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.item import README_FILE, Item, read_item
from lib.documents.metadata import metadata_problem
from lib.documents.routing import FILETYPES_KEY, SESSION_ROUTING_LISTS, WIRING_KEY, filetypes_problem, wiring_problem
from lib.forms.handed import is_text

from .facts import FACTS, NEEDS_FIELD
from .outcomes import ON_FINDING_VALUES

# CONSTANTS ---------------------------------------------------------------- #

NAME_FORM = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
OPTIONAL_FIELDS = ("enabled", FILETYPES_KEY, NEEDS_FIELD, "rule", WIRING_KEY)
REQUIRED_FIELDS = ("when", "on_finding")
SCRIPT = "scripts/check.py"

# HELPERS ---------------------------------------------------------------- #


def _script_problem(item: Item) -> Optional[str]:
    """Return what is wrong with the script of a check, or None: it is a file inside the check's folder."""
    if SCRIPT not in item.scripts:
        return f"{SCRIPT} is missing"
    if not (item.folder / SCRIPT).resolve().is_relative_to(item.folder.resolve()):
        return f"{SCRIPT} leads outside the folder of the check"
    return None


def _are_facts(needs: Any) -> bool:
    """Tell whether a value is a list of names of facts."""
    return isinstance(needs, list) and all(name in FACTS for name in needs)


def _field_problem(frontmatter: dict) -> Optional[str]:
    """Return the first thing wrong with a field of the frontmatter, or None."""
    for field in REQUIRED_FIELDS:
        if not is_text(frontmatter.get(field)):
            return f"{field} is missing"
    if frontmatter["on_finding"] not in ON_FINDING_VALUES:
        return f"on_finding must be one of {', '.join(ON_FINDING_VALUES)}"
    if "rule" in frontmatter and not is_text(frontmatter["rule"]):
        return "rule must be a text with something in it"
    if "enabled" in frontmatter and not isinstance(frontmatter["enabled"], bool):
        return "enabled must be true or false"
    if NEEDS_FIELD in frontmatter and not _are_facts(frontmatter[NEEDS_FIELD]):
        return f"{NEEDS_FIELD} must be a list of facts, each one of {', '.join(FACTS)}"
    if WIRING_KEY in frontmatter:
        problem = wiring_problem(frontmatter[WIRING_KEY], SESSION_ROUTING_LISTS)
        if problem:
            return problem
    return filetypes_problem(frontmatter.get(FILETYPES_KEY, []))


def _check_problem(item: Item) -> Optional[str]:
    """Return the first thing that keeps an item from being a check, or None."""
    if not NAME_FORM.fullmatch(item.name):
        return "the folder's name must be lower case letters and digits, joined by hyphens"
    return _field_problem(item.frontmatter) or _script_problem(item)


def _entry_of(item: Item) -> dict:
    """Build the entry of a check: the fields that its frontmatter gives, with its script as an absolute path."""
    fields = {field: item.frontmatter[field] for field in (*REQUIRED_FIELDS, *OPTIONAL_FIELDS) if field in item.frontmatter}
    fields["script"] = str((item.folder / SCRIPT).resolve())
    return {"name": item.name, "fields": fields}


# CORE - CHECK VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one check and the problems found: a check with a problem of its own gives no entry. A problem of the metadata is reported, and the check stays."""
    item, problems = read_item(Path(path))
    if item is None:
        return [], problems
    problem = _check_problem(item)
    if problem:
        return [], [*problems, problem]
    found = metadata_problem(item.frontmatter)
    if found:
        problems = [*problems, f"{README_FILE}: {found}"]
    return [_entry_of(item)], problems
