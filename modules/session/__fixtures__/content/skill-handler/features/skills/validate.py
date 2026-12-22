"""Validator of a fixture module that handles the content-type `skills`."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.documents.skill_item import read_skill

# CORE - SKILL VALIDATION ---------------------------------------------------------------- #


def validate(path, _limits):
    """Return the entry of one skill folder, and the problems found."""
    fields, problems = read_skill(Path(path))
    return [{"name": Path(path).name, "fields": fields}] if fields else [], problems
