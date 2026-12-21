"""Validator of the fixture content-type `plants`: one JSON file per item, each holding a list of plants with a name and a care text."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path

# CORE - PLANT VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the entries of one item and a list of problems."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [], [f"cannot read: {error}"]
    plants = data.get("plants") if isinstance(data, dict) else None
    if not isinstance(plants, list):
        return [], ["missing plants"]
    return [{"name": plant["name"], "fields": {"care": plant["care"]}} for plant in plants], []
