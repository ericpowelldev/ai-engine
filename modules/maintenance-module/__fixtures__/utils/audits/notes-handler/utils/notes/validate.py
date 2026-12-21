"""Validator of the invented content-type `notes`: one JSON file per item, each holding a list of notes with a name, a text, and an optional `see`."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path

# CORE - NOTE VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the named notes of one item as entries, and a problem for each note without a name."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = [{"name": note["name"], "fields": {"text": note.get("text", ""), "see": note.get("see", "")}} for note in data["notes"] if note.get("name")]
    problems = ["a note has no name" for note in data["notes"] if not note.get("name")]
    return entries, problems
