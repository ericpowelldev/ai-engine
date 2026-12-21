"""The form of a guide, one for a guide of a flow and a guide of the content-type `guides`: its frontmatter, its fields, and how its trigger and wiring are read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from lib.documents.routing import FILETYPES_KEY, wiring_problem
from lib.forms.handed import is_text
from lib.forms.procedure import STARTED_BY_ARCHITECT

# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_TRIGGER = "auto"
DESCRIPTION_LIMIT = "description_chars"
TRIGGER_AUTO = "auto"
TRIGGERS = ("auto", "by_name", "manual")

# The lists of a `wiring` group that route an entry. Every other key of the group is the group of keys for one brand.
ROUTING_LISTS = ("agent_roles", "agent_brands", "platforms")

# Who may start the procedure of a guide, by the guide's trigger.
STARTED_BY_OF_TRIGGER = {"by_name": None, "manual": STARTED_BY_ARCHITECT}

# HELPERS ---------------------------------------------------------------- #


def description_problem(data: dict, limit: Optional[int]) -> Optional[str]:
    """Return what is wrong with the description of a document, or None. It is checked against the limit when one is given."""
    description = data.get("description")
    if not is_text(description):
        return "description must be a text with something in it"
    if limit is not None and len(description) > limit:
        return f"the description is over the limit of {DESCRIPTION_LIMIT}"
    return None


def metadata_problem(data: dict) -> Optional[str]:
    """Return what is wrong with the `metadata` of a document, or None."""
    if "metadata" in data and not isinstance(data["metadata"], dict):
        return "metadata must be a group"
    return None


# CORE - GUIDE FORM ---------------------------------------------------------------- #


def guide_frontmatter_problem(data: dict, limit: Optional[int], *, allow_filetypes: bool) -> Optional[str]:
    """Return the first thing wrong with the frontmatter of a guide, or None. Only a guide that allows `filetypes` may hold it, and the form of its patterns is for the routing checks to say."""
    problem = description_problem(data, limit)
    if problem:
        return problem
    if "input" in data and not isinstance(data["input"], str):
        return "input must be a text"
    if "trigger" in data and data["trigger"] not in TRIGGERS:
        return f"trigger must be one of {', '.join(TRIGGERS)}"
    if "wiring" in data:
        problem = wiring_problem(data["wiring"], ROUTING_LISTS)
        if problem:
            return problem
    if FILETYPES_KEY in data and not allow_filetypes:
        return f"{FILETYPES_KEY} does not apply here"
    return metadata_problem(data)


def guide_fields(data: dict, body: str, *, allow_filetypes: bool) -> dict:
    """Build the fields of a guide from its frontmatter and body, with the plain case for each missing field. Only a guide that allows `filetypes` has the field."""
    fields = {
        "description": data["description"],
        "input": data.get("input", ""),
        "trigger": data.get("trigger", DEFAULT_TRIGGER),
        "wiring": data.get("wiring", {}),
        "metadata": data.get("metadata", {}),
        "body": body,
    }
    if allow_filetypes:
        fields[FILETYPES_KEY] = data.get(FILETYPES_KEY, [])
    return fields


def brand_keys_of(wiring: dict) -> dict:
    """Give the groups of keys per brand of a `wiring` group: each key that is no routing list."""
    return {key: dict(group) for key, group in wiring.items() if key not in ROUTING_LISTS}


def visible_items(folder: Path) -> List[Path]:
    """List the visible items of a folder in name order."""
    return sorted((item for item in folder.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)
