"""Validator of the content-type `guides`: reads one guide file or one guide folder and returns one entry per valid guide."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from lib.documents.documents import read_document
from lib.documents.guide_form import DESCRIPTION_LIMIT, guide_fields, guide_frontmatter_problem, visible_items
from lib.documents.routing import count_limit

# CONSTANTS ---------------------------------------------------------------- #

MARKDOWN_SUFFIX = ".md"

# HELPERS ---------------------------------------------------------------- #


def _validate_file(path: Path, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Return the entry of a guide that sits directly in the content-type's path."""
    if path.suffix != MARKDOWN_SUFFIX:
        return [], [f"{path.name}: a guide is a markdown document"]
    data, body, problem = read_document(path)
    if problem:
        return [], [f"{path.name}: {problem}"]
    if data is None:
        return [], [f"{path.name}: a document without frontmatter belongs in a guide folder"]
    problem = guide_frontmatter_problem(data, limit, allow_filetypes=True)
    if problem:
        return [], [f"{path.name}: {problem}"]
    fields = {**guide_fields(data, body, allow_filetypes=True), "folder": "", "background": []}
    return [{"name": path.stem, "fields": fields}], []


def _validate_folder(path: Path, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Return the entries of the guides of a guide folder, each with the background documents of the folder."""
    guides: List[Tuple[str, dict]] = []
    background: List[dict] = []
    problems: List[str] = []
    for item in visible_items(path):
        if item.is_dir() or item.suffix != MARKDOWN_SUFFIX:
            problems.append(f"{item.name}: a guide folder holds markdown documents only, so it is left out")
            continue
        data, body, problem = read_document(item)
        if problem:
            problems.append(f"{item.name}: {problem}")
        elif data is None:
            background.append({"file": item.name, "body": body})
        else:
            problem = guide_frontmatter_problem(data, limit, allow_filetypes=True)
            if problem:
                problems.append(f"{item.name}: {problem}")
            else:
                guides.append((item.stem, guide_fields(data, body, allow_filetypes=True)))
    if not guides:
        problems.append("the guide folder holds no guide")
    entries = [{"name": name, "fields": {**fields, "folder": path.name, "background": list(background)}} for name, fields in guides]
    return entries, problems


# CORE - GUIDE VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of one guide file or guide folder and the problems found. A guide with a problem is left out and the others stay. A guide whose description is over the limit `description_chars` is left out."""
    path = Path(path)
    limit = count_limit(limits, DESCRIPTION_LIMIT)
    if path.is_dir():
        return _validate_folder(path, limit)
    return _validate_file(path, limit)
