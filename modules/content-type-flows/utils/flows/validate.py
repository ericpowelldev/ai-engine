"""Validator of the content-type `flows`: reads one flow folder and returns one entry for the flow, with its README, its guides, and its other documents by name in the field `documents`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from baseline.content.steps import DOCUMENT_NAME_SEPARATOR, DOCUMENTS_FIELD
from lib.documents.documents import read_document
from lib.documents.guide_form import DESCRIPTION_LIMIT, ROUTING_LISTS, description_problem, guide_fields, guide_frontmatter_problem, metadata_problem, visible_items
from lib.documents.routing import count_limit, wiring_problem

# TYPES ---------------------------------------------------------------- #


class _Flow:
    """What one pass over a flow folder collects."""

    def __init__(self) -> None:
        self.readme: Optional[Tuple[dict, str]] = None
        self.guides: List[dict] = []
        self.documents: Dict[str, str] = {}
        self.problems: List[str] = []
        self.broken = False

    def fail(self, label: str, problem: str) -> None:
        """Record a problem that leaves the whole flow out."""
        self.problems.append(f"{label}: {problem}")
        self.broken = True


# CONSTANTS ---------------------------------------------------------------- #

END_FILE = "end.md"
FLOW_WIRING_LISTS = ("agent_brands", "platforms")
MARKDOWN_SUFFIX = ".md"
README_FILE = "README.md"
START_FILE = "start.md"

# HELPERS ---------------------------------------------------------------- #


def _readme_problem(data: dict, limit: Optional[int]) -> Optional[str]:
    """Return what is wrong with the description, wiring, and metadata of a README, or None. A flow is for no role, so the list `agent_roles` does not apply."""
    problem = description_problem(data, limit)
    if problem:
        return problem
    if "wiring" in data:
        problem = wiring_problem(data["wiring"], FLOW_WIRING_LISTS, ROUTING_LISTS)
        if problem:
            return problem
    return metadata_problem(data)


def _guide_of_flow(name: str, data: dict, body: str) -> dict:
    """Build the fields of a guide of the flow: the guide's fields and its name."""
    return {"name": name, **guide_fields(data, body, allow_filetypes=False)}


def _take_readme(flow: _Flow, path: Path, limit: Optional[int]) -> None:
    """Read the README: its frontmatter is the flow's own."""
    data, body, problem = read_document(path)
    if problem is None and data is None:
        problem = "the README needs frontmatter with a description"
    problem = problem or _readme_problem(data, limit)
    if problem:
        flow.fail(path.name, problem)
        return
    flow.readme = (data, body)


def _take_edge(flow: _Flow, path: Path) -> None:
    """Read `start.md` or `end.md`: a document without frontmatter, kept by its file name without `.md`."""
    data, body, problem = read_document(path)
    if problem is None and data is not None:
        problem = "start.md and end.md take no frontmatter"
    if problem:
        flow.fail(path.name, problem)
    else:
        flow.documents[path.stem] = body


def _take_other(flow: _Flow, path: Path, limit: Optional[int]) -> None:
    """Read any other document: with frontmatter it is a guide, and without it a background document, kept by its file name without `.md`."""
    if DOCUMENT_NAME_SEPARATOR in path.stem:
        flow.problems.append(f"{path.name}: a document's name may not hold {DOCUMENT_NAME_SEPARATOR}, so it is left out")
        return
    data, body, problem = read_document(path)
    if problem is None and data is not None:
        problem = guide_frontmatter_problem(data, limit, allow_filetypes=False)
    if problem:
        flow.problems.append(f"{path.name}: {problem}")
    elif data is None:
        flow.documents[path.stem] = body
    else:
        flow.guides.append(_guide_of_flow(path.stem, data, body))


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
    """Build the fields of a flow's entry: the README's keys and body, the guides, and the field `documents`, which holds `start.md`, `end.md`, and each background document by its file name without `.md`."""
    data, body = flow.readme
    return {
        "description": data["description"],
        "wiring": data.get("wiring", {}),
        "metadata": data.get("metadata", {}),
        "readme": body,
        "guides": flow.guides,
        DOCUMENTS_FIELD: flow.documents,
    }


# CORE - FLOW VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one flow folder and the problems found. A guide with a problem is left out, and a flow whose README, `start.md`, or `end.md` has one is left out whole."""
    path = Path(path)
    limit = count_limit(limits, DESCRIPTION_LIMIT)
    if not path.is_dir():
        return [], [f"{path.name}: a flow is a folder"]
    if DOCUMENT_NAME_SEPARATOR in path.name:
        return [], [f"{path.name}: a flow's name may not hold {DOCUMENT_NAME_SEPARATOR}, so it is left out"]
    flow = _Flow()
    for item in visible_items(path):
        _take_document(flow, item, limit)
    if flow.readme is None and not flow.broken:
        flow.fail(README_FILE, "the flow has no README")
    if flow.broken:
        return [], flow.problems
    return [{"name": path.name, "fields": _flow_fields(flow)}], flow.problems
