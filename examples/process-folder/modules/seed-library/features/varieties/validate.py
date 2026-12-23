"""Validator of the content-type `varieties`: reads one markdown document of a seed variety and returns one entry, named by the file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from lib.documents.documents import read_document
from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

MARKDOWN_SUFFIX = ".md"

# CORE - VARIETY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of a variety document and the problems found. A document with a fault in its form gives no entry. No limit is judged here, so `limits` goes unread."""
    path = Path(path)
    if path.suffix != MARKDOWN_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a markdown document"]
    data, body, problem = read_document(path)
    if problem:
        return [], [f"{path.name}: {problem}"]
    if data is None or not is_text(data.get("description")):
        return [], [f"{path.name}: the frontmatter needs a description that is a text with something in it"]
    if not is_text(body):
        return [], [f"{path.name}: the document has no body"]
    return [{"name": path.stem, "fields": {"description": data["description"], "body": body}}], []
