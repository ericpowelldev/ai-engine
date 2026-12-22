"""The fields that a skill adds to the form of an item, one for a skill of its own and a skill inside another item (who starts it, its input, its file patterns, and its `wiring` group), the check of its `metadata`, and the handed skill built from them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Mapping, Optional, Tuple

from lib.documents.item import DOCUMENTS_FIELD, README_FILE, Item, description_problem, description_warning, read_item
from lib.documents.metadata import metadata_problem
from lib.documents.routing import FILETYPES_KEY, ROUTING_LISTS, WIRING_KEY, brand_keys_of, filetypes_problem, wiring_problem
from lib.forms.skill import DEFAULT_CONTENT_TYPE, INPUT_FIELD, TRIGGERED_BY_ANY, TRIGGERED_BY_FIELD, build_skill, triggered_by_problem

# HELPERS ---------------------------------------------------------------- #


def _frontmatter_problem(frontmatter: dict) -> Optional[str]:
    """Return the first thing wrong with the frontmatter of a skill, or None."""
    problem = description_problem(frontmatter) or triggered_by_problem(frontmatter)
    if problem:
        return problem
    if not isinstance(frontmatter.get(INPUT_FIELD, ""), str):
        return f"{INPUT_FIELD} must be a text"
    return wiring_problem(frontmatter.get(WIRING_KEY, {}), ROUTING_LISTS) or filetypes_problem(frontmatter.get(FILETYPES_KEY, []))


# CORE - SKILL ITEM ---------------------------------------------------------------- #


def skill_fields(item: Item) -> Tuple[Optional[dict], Optional[str]]:
    """Give the fields of a skill from its item, with the plain case for each missing one, or None and the first thing wrong with its frontmatter."""
    problem = _frontmatter_problem(item.frontmatter)
    if problem:
        return None, problem
    fields = {
        "description": item.frontmatter["description"],
        TRIGGERED_BY_FIELD: item.frontmatter.get(TRIGGERED_BY_FIELD, TRIGGERED_BY_ANY),
        INPUT_FIELD: item.frontmatter.get(INPUT_FIELD, ""),
        FILETYPES_KEY: item.frontmatter.get(FILETYPES_KEY, []),
        WIRING_KEY: item.frontmatter.get(WIRING_KEY, {}),
        "body": item.body,
        DOCUMENTS_FIELD: item.documents,
    }
    return fields, None


def read_skill(folder: Path, description_limit: Optional[int] = None, cut_percent: Optional[int] = None) -> Tuple[Optional[dict], List[str]]:
    """Read the skill in a folder, giving its fields, or None when its `README.md` cannot be used, with the problems found. A description over its cap and a problem of the metadata are among them, and the skill stays."""
    item, problems = read_item(folder)
    if item is None:
        return None, problems
    fields, problem = skill_fields(item)
    found = [text for text in (problem, description_warning(item.frontmatter, description_limit, cut_percent), metadata_problem(item.frontmatter)) if text]
    return fields, [*(f"{README_FILE}: {text}" for text in found), *problems]


def handed_skill(name: str, fields: Mapping, module_folder: str, folder: str, content_type: str = DEFAULT_CONTENT_TYPE, text_name: Optional[str] = None) -> dict:
    """Build the handed skill of a skill's fields, as brought by the module in a folder, from the skill's own folder. A text name is what the content steps know its texts by, when it differs from the name."""
    return build_skill(
        name,
        fields["description"],
        fields["body"],
        triggered_by=fields[TRIGGERED_BY_FIELD],
        input_hint=fields[INPUT_FIELD] or None,
        filetypes=fields[FILETYPES_KEY],
        brand_keys=brand_keys_of(fields[WIRING_KEY]),
        text_name=text_name,
        content_type=content_type,
        module_folder=module_folder,
        folder=folder,
    )
