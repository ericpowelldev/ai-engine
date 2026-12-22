"""Validator of the content-type `skills`: reads one skill folder and returns its entry, with the documents of the folder `~shared` beside it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from lib.documents.item import DESCRIPTION_LIMIT, SHARED_FIELD, SHARED_FOLDER, read_shared
from lib.documents.routing import count_limit
from lib.documents.skill_item import read_skill
from lib.options.caps import cut_percent_in

# CORE - SKILL VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one skill folder, or none when its `README.md` cannot be used, and the problems found. The folder `~shared` is no skill, so it gives only the problems of its files."""
    folder = Path(path)
    if folder.name == SHARED_FOLDER and folder.is_dir():
        return [], read_shared(folder)[1]
    fields, problems = read_skill(folder, count_limit(limits, DESCRIPTION_LIMIT), cut_percent_in(limits))
    if not fields:
        return [], problems
    shared, _problems = read_shared(folder.parent / SHARED_FOLDER)
    return [{"name": folder.name, "fields": {**fields, SHARED_FIELD: shared} if shared else fields}], problems
