"""A file of the faulty engine that reaches the home folder."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

# CORE - PLACES ---------------------------------------------------------------- #


def notes_folder():
    """Give a folder in the home folder."""
    return Path.home() / "notes"
