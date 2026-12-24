"""Validator of the content-type `instructions`: one markdown document with a frontmatter and a body, an entry named by the document's file name without `.md`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from lib.documents.documents import read_document
from lib.documents.routing import ROUTING_LISTS, WIRING_KEY, wiring_problem

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_SUFFIX = ".md"
DESCRIPTION_KEY = "description"

# HELPERS ---------------------------------------------------------------- #


def _problems_of(frontmatter, body: str) -> List[str]:
    """List what is wrong with the form of a document's frontmatter and body."""
    if frontmatter is None:
        return ["the document has no frontmatter"]
    problems: List[str] = []
    description = frontmatter.get(DESCRIPTION_KEY)
    if not isinstance(description, str) or not description.strip():
        problems.append(f"the frontmatter has no {DESCRIPTION_KEY}")
    routing = wiring_problem(frontmatter.get(WIRING_KEY, {}), ROUTING_LISTS)
    if routing:
        problems.append(routing)
    if not body:
        problems.append("the body is empty")
    return problems


# CORE - INSTRUCTION VALIDATION ---------------------------------------------------------------- #


def validate(path: Path, limits: dict) -> Tuple[List[dict], List[str]]:
    """Return the one entry of an instructions document, with its description, its `wiring` group, and its body, or no entry and the problems."""
    path = Path(path)
    if path.suffix != DOCUMENT_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a markdown document"]
    frontmatter, body, problem = read_document(path)
    if problem:
        return [], [problem]
    body = body.strip()
    problems = _problems_of(frontmatter, body)
    if problems:
        return [], problems
    return [{"name": path.stem, "fields": {"description": frontmatter[DESCRIPTION_KEY].strip(), WIRING_KEY: frontmatter.get(WIRING_KEY, {}), "body": body}}], []
