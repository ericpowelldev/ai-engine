"""The form of a part for a worker: a text that a worker carries, with the content-type it comes from."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional

from lib.forms.handed import text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

WORKER_PART = "worker_part"
WORKER_PART_FIELDS = ("content_type", "text")

# CORE - WORKER PARTS ---------------------------------------------------------------- #


def build_worker_part(content_type: str, text: str) -> dict:
    """Build a part for a worker."""
    return {"content_type": content_type, "text": text}


def worker_part_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a part for a worker, or None."""
    return text_fields_problem(value, WORKER_PART_FIELDS)
