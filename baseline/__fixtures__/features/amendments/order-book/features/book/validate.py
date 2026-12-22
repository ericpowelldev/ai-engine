"""Validator of the fixture module order-book: a file that lists its entries as they are."""

# IMPORTS ---------------------------------------------------------------- #

import json

# CORE - VALIDATION ---------------------------------------------------------------- #


def validate(path, limits):
    """Give the entries that the file lists."""
    return json.loads(path.read_text(encoding="utf-8")), []
