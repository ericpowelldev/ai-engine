"""Validator of the fixture module pantry for its skills and its trips: an item in the form of a skill, a trip with skills of its own."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.documents.item import SKILLS_FIELD, read_item, visible_items
from lib.documents.skill_item import skill_fields

# CORE - VALIDATION ---------------------------------------------------------------- #


def validate(path, limits):
    """Give the entry of one item with the skills inside it, and the problems found."""
    item, problems = read_item(path, apart=(SKILLS_FIELD,))
    if item is None:
        return [], problems
    fields, problem = skill_fields(item)
    if problem:
        return [], [*problems, problem]
    inner = Path(path) / SKILLS_FIELD
    if inner.is_dir():
        fields[SKILLS_FIELD] = {folder.name: skill_fields(read_item(folder)[0])[0] for folder in visible_items(inner)}
    return [{"name": item.name, "fields": fields}], problems
