"""Validator of the skills of the temporary session, which loads no stock module that handles them."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.documents.skill_item import read_skill

# CORE - SKILL VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the entry of one skill folder, or none when it cannot be read, and the problems found."""
    fields, problems = read_skill(Path(path))
    return [{"name": Path(path).name, "fields": fields}] if fields else [], problems
