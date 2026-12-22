"""Validator of the content-type `skills`: one folder per skill."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.documents.skill_item import read_skill

# CORE - SKILL VALIDATION ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the entry of one skill folder, and the problems found."""
    fields, problems = read_skill(Path(path), None)
    return [{"name": Path(path).name, "fields": fields}] if fields else [], problems
