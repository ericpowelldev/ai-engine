"""Validator of the content-type `varieties`: reads one markdown document of a seed variety and returns one entry, named by the file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_document
from lib.forms.handed import is_text
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

DESCRIPTION_LIMIT = "description_chars"
MARKDOWN_SUFFIX = ".md"

# HELPERS ---------------------------------------------------------------- #


def _description_limit(limits: Any) -> Tuple[Optional[int], Optional[str]]:
    """Give the most characters a description may have, from the limit `description_chars`, or None when no whole number is set, and the problem of one that is set and is none."""
    limit = limits.get(DESCRIPTION_LIMIT) if isinstance(limits, dict) else None
    if limit is None or (isinstance(limit, int) and not isinstance(limit, bool)):
        return limit, None
    return None, f"the limit {DESCRIPTION_LIMIT} is not a whole number, so no cap holds"


# CORE - VARIETY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of a variety document and the problems found. A document with a fault in its form gives no entry. A description over its cap is reported, and the entry stays."""
    path = Path(path)
    if path.suffix != MARKDOWN_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a markdown document"]
    data, body, problem = read_document(path)
    if problem:
        return [], [f"{path.name}: {problem}"]
    if data is None or not is_text(data.get("description")):
        return [], [f"{path.name}: the frontmatter needs a description that is a text with something in it"]
    limit, limit_problem = _description_limit(limits)
    warning = soft_cap_warning("the description", len(data["description"]), limit, cut_percent_in(limits))
    warnings = [f"{path.name}: {found}" for found in (limit_problem, warning) if found]
    if not is_text(body):
        return [], [f"{path.name}: the document has no body", *warnings]
    return [{"name": path.stem, "fields": {"description": data["description"], "body": body}}], warnings
