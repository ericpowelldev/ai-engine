"""Validator of the invented content-type `stones` that marks each entry it reads, so a test can tell which validator ran."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path

# CORE - MARKED STONE VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return each named stone of one item as an entry marked by this validator."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [{"name": stone["name"], "fields": dict(stone, marked=True)} for stone in data["stones"] if "name" in stone], []
