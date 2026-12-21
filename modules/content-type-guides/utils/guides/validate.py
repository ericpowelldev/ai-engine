"""Validator of the content-type `guides`: reads one guide file or one guide folder and returns one entry per valid guide."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_document
from lib.documents.routing import wiring_problem
from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_TRIGGER = "auto"
DESCRIPTION_LIMIT = "description_chars"
GUIDE_WIRING_LISTS = ("agent_roles", "agent_brands", "platforms")
MARKDOWN_SUFFIX = ".md"
TRIGGERS = ("auto", "by_name", "manual")

# HELPERS ---------------------------------------------------------------- #


def _is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def _brand_group_problem(wiring: dict) -> Optional[str]:
    """Return what is wrong with the name of a brand's group in a `wiring` group, or None."""
    for key in wiring:
        if key not in GUIDE_WIRING_LISTS and not is_valid_path_name(key):
            return f"wiring {key} is no brand's name: lowercase letters and digits joined by single hyphens"
    return None


def _description_limit(limits: Any) -> Optional[int]:
    """Give the most characters a description may have, from the limit `description_chars`, or None when no whole number is set."""
    limit = limits.get(DESCRIPTION_LIMIT) if isinstance(limits, dict) else None
    return limit if isinstance(limit, int) and not isinstance(limit, bool) else None


def _frontmatter_problem(data: dict, limit: Optional[int]) -> Optional[str]:
    """Return the first thing wrong with the frontmatter of a guide, or None. A description is checked against the limit when one is given."""
    if not _is_text(data.get("description")):
        return "description must be a text with something in it"
    if limit is not None and len(data["description"]) > limit:
        return f"the description is over the limit of {DESCRIPTION_LIMIT}"
    if "input" in data and not isinstance(data["input"], str):
        return "input must be a text"
    if "trigger" in data and data["trigger"] not in TRIGGERS:
        return f"trigger must be one of {', '.join(TRIGGERS)}"
    if "wiring" in data:
        problem = wiring_problem(data["wiring"], GUIDE_WIRING_LISTS) or _brand_group_problem(data["wiring"])
        if problem:
            return problem
    if "metadata" in data and not isinstance(data["metadata"], dict):
        return "metadata must be a group"
    return None


def _guide_fields(data: dict, body: str) -> dict:
    """Build the fields of a guide from its frontmatter and body, with the plain case for each missing field."""
    return {
        "description": data["description"],
        "input": data.get("input", ""),
        "trigger": data.get("trigger", DEFAULT_TRIGGER),
        "wiring": data.get("wiring", {}),
        "metadata": data.get("metadata", {}),
        "filetypes": data.get("filetypes", []),
        "body": body,
    }


def _documents_of(folder: Path) -> List[Path]:
    """List the visible items of a folder in name order."""
    return sorted((item for item in folder.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def _validate_file(path: Path, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Return the entry of a guide that sits directly in the content-type's path."""
    if path.suffix != MARKDOWN_SUFFIX:
        return [], [f"{path.name}: a guide is a markdown document"]
    data, body, problem = read_document(path)
    if problem:
        return [], [f"{path.name}: {problem}"]
    if data is None:
        return [], [f"{path.name}: a document without frontmatter belongs in a guide folder"]
    problem = _frontmatter_problem(data, limit)
    if problem:
        return [], [f"{path.name}: {problem}"]
    fields = {**_guide_fields(data, body), "folder": "", "background": []}
    return [{"name": path.stem, "fields": fields}], []


def _validate_folder(path: Path, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Return the entries of the guides of a guide folder, each with the background documents of the folder."""
    guides: List[Tuple[str, dict]] = []
    background: List[dict] = []
    problems: List[str] = []
    for item in _documents_of(path):
        if item.is_dir() or item.suffix != MARKDOWN_SUFFIX:
            problems.append(f"{item.name}: a guide folder holds markdown documents only, so it is left out")
            continue
        data, body, problem = read_document(item)
        if problem:
            problems.append(f"{item.name}: {problem}")
        elif data is None:
            background.append({"file": item.name, "body": body})
        else:
            problem = _frontmatter_problem(data, limit)
            if problem:
                problems.append(f"{item.name}: {problem}")
            else:
                guides.append((item.stem, _guide_fields(data, body)))
    if not guides:
        problems.append("the guide folder holds no guide")
    entries = [{"name": name, "fields": {**fields, "folder": path.name, "background": list(background)}} for name, fields in guides]
    return entries, problems


# CORE - GUIDE VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of one guide file or guide folder and the problems found. A guide with a problem is left out and the others stay. A guide whose description is over the limit `description_chars` is left out."""
    path = Path(path)
    limit = _description_limit(limits)
    if path.is_dir():
        return _validate_folder(path, limit)
    return _validate_file(path, limit)
