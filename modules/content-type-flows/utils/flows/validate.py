"""Validator of the content-type `flows`: reads one flow folder and returns one entry for the flow, with its guides and documents."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_document
from lib.documents.routing import wiring_problem
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


class _Flow:
    """What one pass over a flow folder collects."""

    def __init__(self) -> None:
        self.readme: Optional[Tuple[dict, str]] = None
        self.guides: List[dict] = []
        self.background: List[dict] = []
        self.start = ""
        self.end = ""
        self.problems: List[str] = []
        self.broken = False

    def fail(self, label: str, problem: str) -> None:
        """Record a problem that leaves the whole flow out."""
        self.problems.append(f"{label}: {problem}")
        self.broken = True


# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_TRIGGER = "auto"
DESCRIPTION_LIMIT = "description_chars"
END_FILE = "end.md"
FLOW_WIRING_LISTS = ("agent_brands", "platforms")
GUIDE_WIRING_LISTS = ("agent_roles", "agent_brands", "platforms")
MARKDOWN_SUFFIX = ".md"
# The word that the session's flow holds when the default behavior was chosen, so no flow may have it as its name.
NO_FLOW_NAME = "none"
README_FILE = "README.md"
START_FILE = "start.md"
TRIGGERS = ("auto", "by_name", "manual")

# HELPERS ---------------------------------------------------------------- #


def _is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def _description_limit(limits: Any) -> Optional[int]:
    """Give the most characters a description may have, from the limit `description_chars`, or None when no whole number is set."""
    limit = limits.get(DESCRIPTION_LIMIT) if isinstance(limits, dict) else None
    return limit if isinstance(limit, int) and not isinstance(limit, bool) else None


def _wiring_group_problem(wiring: Any, lists: Tuple[str, ...]) -> Optional[str]:
    """Return what is wrong with a `wiring` group that allows the given lists, or None: its form, and the name of each brand's group."""
    problem = wiring_problem(wiring, lists, GUIDE_WIRING_LISTS)
    if problem:
        return problem
    for key in wiring:
        if key not in GUIDE_WIRING_LISTS and not is_valid_path_name(key):
            return f"wiring {key} is no brand's name: lowercase letters and digits joined by single hyphens"
    return None


def _common_problem(data: dict, limit: Optional[int], lists: Tuple[str, ...]) -> Optional[str]:
    """Return what is wrong with the description, wiring, and metadata of a README or a guide, or None."""
    description = data.get("description")
    if not _is_text(description):
        return "description must be a text with something in it"
    if limit is not None and len(description) > limit:
        return f"description is over the limit of {DESCRIPTION_LIMIT}"
    if "wiring" in data:
        problem = _wiring_group_problem(data["wiring"], lists)
        if problem:
            return problem
    if "metadata" in data and not isinstance(data["metadata"], dict):
        return "metadata must be a group"
    return None


def _guide_problem(data: dict, limit: Optional[int]) -> Optional[str]:
    """Return the first thing wrong with the frontmatter of a guide of the flow, or None."""
    problem = _common_problem(data, limit, GUIDE_WIRING_LISTS)
    if problem:
        return problem
    if "input" in data and not isinstance(data["input"], str):
        return "input must be a text"
    if "trigger" in data and data["trigger"] not in TRIGGERS:
        return f"trigger must be one of {', '.join(TRIGGERS)}"
    return None


def _guide_fields(name: str, data: dict, body: str) -> dict:
    """Build the fields of a guide of the flow, with the plain case for each missing field."""
    return {
        "name": name,
        "description": data["description"],
        "input": data.get("input", ""),
        "trigger": data.get("trigger", DEFAULT_TRIGGER),
        "wiring": data.get("wiring", {}),
        "metadata": data.get("metadata", {}),
        "body": body,
    }


def _documents_of(folder: Path) -> List[Path]:
    """List the visible items of a folder in name order."""
    return sorted((item for item in folder.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def _take_readme(flow: _Flow, path: Path, limit: Optional[int]) -> None:
    """Read the README: its frontmatter is the flow's own."""
    data, body, problem = read_document(path)
    if problem is None and data is None:
        problem = "the README needs frontmatter with a description"
    problem = problem or _common_problem(data, limit, FLOW_WIRING_LISTS)
    if problem:
        flow.fail(path.name, problem)
        return
    flow.readme = (data, body)


def _take_edge(flow: _Flow, path: Path) -> None:
    """Read `start.md` or `end.md`: a document without frontmatter."""
    data, body, problem = read_document(path)
    if problem is None and data is not None:
        problem = "a document with this name has no frontmatter"
    if problem:
        flow.fail(path.name, problem)
    elif path.name == START_FILE:
        flow.start = body
    else:
        flow.end = body


def _take_other(flow: _Flow, path: Path, limit: Optional[int]) -> None:
    """Read any other document: with frontmatter it is a guide, and without it background."""
    data, body, problem = read_document(path)
    if problem is None and data is not None:
        problem = _guide_problem(data, limit)
    if problem:
        flow.problems.append(f"{path.name}: {problem}")
    elif data is None:
        flow.background.append({"file": path.name, "body": body})
    else:
        flow.guides.append(_guide_fields(path.stem, data, body))


def _take_document(flow: _Flow, path: Path, limit: Optional[int]) -> None:
    """Sort one item of the flow folder into its place."""
    if path.is_dir() or path.suffix != MARKDOWN_SUFFIX:
        flow.problems.append(f"{path.name}: a flow folder holds markdown documents only, so it is left out")
    elif path.name == README_FILE:
        _take_readme(flow, path, limit)
    elif path.name in (START_FILE, END_FILE):
        _take_edge(flow, path)
    else:
        _take_other(flow, path, limit)


def _flow_fields(flow: _Flow) -> dict:
    """Build the fields of a flow's entry from what the pass over its folder collected."""
    data, body = flow.readme
    return {
        "description": data["description"],
        "wiring": data.get("wiring", {}),
        "metadata": data.get("metadata", {}),
        "readme": body,
        "guides": flow.guides,
        "start": flow.start,
        "end": flow.end,
        "background": flow.background,
    }


# CORE - FLOW VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one flow folder and the problems found. A guide with a problem is left out, and a flow whose README, `start.md`, or `end.md` has one is left out whole."""
    path = Path(path)
    limit = _description_limit(limits)
    if not path.is_dir():
        return [], [f"{path.name}: a flow is a folder"]
    if path.name == NO_FLOW_NAME:
        return [], [f"{path.name}: a flow cannot be named {NO_FLOW_NAME}, the word for no flow"]
    flow = _Flow()
    for item in _documents_of(path):
        _take_document(flow, item, limit)
    if flow.readme is None and not flow.broken:
        flow.fail(README_FILE, "the flow has no README")
    if flow.broken:
        return [], flow.problems
    return [{"name": path.name, "fields": _flow_fields(flow)}], flow.problems
