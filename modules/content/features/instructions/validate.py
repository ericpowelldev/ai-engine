"""Validator of the content-type `instructions`: one markdown document with a frontmatter and a body, an entry named by the document's file name without `.md`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from lib.documents.documents import read_document
from lib.documents.routing import count_limit
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_SUFFIX = ".md"
DESCRIPTION_KEY = "description"
BODY_CHARS_LIMIT = "body_chars"

# HELPERS ---------------------------------------------------------------- #


def _problems_of(frontmatter, body: str) -> List[str]:
    """List what is wrong with the form of a document's frontmatter and body."""
    if frontmatter is None:
        return ["the document has no frontmatter"]
    problems: List[str] = []
    description = frontmatter.get(DESCRIPTION_KEY)
    if not isinstance(description, str) or not description.strip():
        problems.append(f"the frontmatter has no {DESCRIPTION_KEY}")
    if not body:
        problems.append("the body is empty")
    return problems


# CORE - INSTRUCTION VALIDATION ---------------------------------------------------------------- #


def validate(path: Path, limits: dict) -> Tuple[List[dict], List[str]]:
    """Return the one entry of an instructions document, with its description and its body, or no entry and the problems. A body over the cap `body_chars` is reported, and the entry stays."""
    path = Path(path)
    if path.suffix != DOCUMENT_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a markdown document"]
    frontmatter, body, problem = read_document(path)
    if problem:
        return [], [problem]
    body = body.strip()
    problems = _problems_of(frontmatter, body)
    warning = soft_cap_warning("the body", len(body), count_limit(limits if isinstance(limits, dict) else {}, BODY_CHARS_LIMIT), cut_percent_in(limits))
    warnings = [warning] if warning else []
    if problems:
        return [], problems + warnings
    return [{"name": path.stem, "fields": {"description": frontmatter[DESCRIPTION_KEY].strip(), "body": body}}], warnings
