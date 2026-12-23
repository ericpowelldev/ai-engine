"""shelf.py: a file that cuts a text to a cap, types a cap, only passes a call on, reads an option of another feature, and uses a form that no document names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.bread_part import read_parts

# CORE - SHELF ---------------------------------------------------------------- #


def label_of(text: str, limits: dict) -> str:
    """Give the label of a loaf."""
    return text[: limits["label_chars"]]


def is_too_long(text: str) -> bool:
    """Tell whether a label is too long for the shelf."""
    return len(text) > 400


def parts_of(handed: dict) -> list:
    """List the parts of the shelf."""
    return read_parts(handed)


def seconds_of(options: dict) -> int:
    """Give the seconds after which the shelf is given up."""
    return options["weights"]["give_up_seconds"]


SHOWN = (label_of("rye", {"label_chars": 9}), is_too_long("rye"), parts_of({}), seconds_of({}))
