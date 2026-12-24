"""Validator of the content-type `flows`: reads one flow folder and returns one entry for the flow, with its `README.md`, its other documents, and its skills by name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from lib.documents.item import DOCUMENTS_FIELD, MARKDOWN_SUFFIX, README_FILE, SKILLS_FIELD, description_problem, read_item, visible_items
from lib.documents.metadata import metadata_problem
from lib.documents.routing import ROUTING_LISTS, SESSION_ROUTING_LISTS, WIRING_KEY, wiring_problem
from lib.documents.skill_item import read_skill
from lib.sessions.flow import DEFAULT_FLOW

# CONSTANTS ---------------------------------------------------------------- #

# The documents that a flow is opened and closed with: a flow that has one which cannot be read is left out whole.
START_DOCUMENT = "start"
END_DOCUMENT = "end"

RESERVED_NAME_PROBLEM = "{name}: a flow may not have this name, which is that of the default flow"

# HELPERS ---------------------------------------------------------------- #


def _skills_in(folder: Path) -> Tuple[Dict[str, dict], List[str]]:
    """Read the skills in a flow's folder `skills/`, by name, with the problems found. A skill with a fault in its `README.md` is left out."""
    skills: Dict[str, dict] = {}
    problems: List[str] = []
    for path in visible_items(folder) if folder.is_dir() else ():
        fields, found = read_skill(path)
        problems.extend(f"{SKILLS_FIELD}/{path.name}: {problem}" for problem in found)
        if fields:
            skills[path.name] = fields
    return skills, problems


# CORE - FLOW VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one flow folder, or none when its name is reserved or its `README.md`, its start, or its end cannot be used, and the problems found."""
    folder = Path(path)
    if folder.name == DEFAULT_FLOW:
        return [], [RESERVED_NAME_PROBLEM.format(name=folder.name)]
    item, problems = read_item(folder, apart=(SKILLS_FIELD,))
    if item is None:
        return [], problems
    if any(name not in item.documents and (folder / f"{name}{MARKDOWN_SUFFIX}").exists() for name in (START_DOCUMENT, END_DOCUMENT)):
        return [], problems
    wiring = item.frontmatter.get(WIRING_KEY, {})
    problem = description_problem(item.frontmatter) or wiring_problem(wiring, SESSION_ROUTING_LISTS, ROUTING_LISTS)
    if problem:
        return [], [f"{README_FILE}: {problem}", *problems]
    found = metadata_problem(item.frontmatter)
    if found:
        problems = [f"{README_FILE}: {found}", *problems]
    skills, skill_problems = _skills_in(folder / SKILLS_FIELD)
    fields = {"description": item.frontmatter["description"], WIRING_KEY: wiring, "body": item.body, DOCUMENTS_FIELD: item.documents, SKILLS_FIELD: skills}
    return [{"name": item.name, "fields": fields}], problems + skill_problems
