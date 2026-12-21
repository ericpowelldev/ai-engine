"""The form of the place of a transcript reader: the brand whose transcripts it reads, and the absolute path of its Python file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Tuple

from lib.forms.handed import handed_forms, text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

TRANSCRIPT_READER = "transcript_reader"
TRANSCRIPT_READER_FIELDS = ("brand", "path")

# CORE - TRANSCRIPT READER FORM ---------------------------------------------------------------- #


def build_transcript_reader(brand: str, path) -> dict:
    """Build the place of a transcript reader."""
    return {"brand": brand, "path": str(path)}


def transcript_reader_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the place of a transcript reader, or None. The path must be absolute, since the scripts that load it run from any folder."""
    problem = text_fields_problem(value, TRANSCRIPT_READER_FIELDS)
    if problem:
        return problem
    return None if Path(value["path"]).is_absolute() else "the value's path is not absolute"


def transcript_reader_for(handoffs, brand: str) -> Tuple[Optional[dict], Optional[str]]:
    """Give the last place of a transcript reader handed for a brand, a later module winning, or None and the problem."""
    values, _problems = handed_forms(handoffs, TRANSCRIPT_READER, transcript_reader_problem)
    found = [value for value in values if value["brand"] == brand]
    if not found:
        return None, f"no transcript reader is handed for the brand {brand}"
    return found[-1], None
