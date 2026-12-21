"""Validator of the content-type `glossary`: reads one JSON glossary document and returns one entry per valid term, named by the term."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_SUFFIX = ".json"
MEANING_LIMIT = "meaning_chars"
TERMS_KEY = "terms"
WIRING_KEY = "wiring"
WIRING_LISTS = ("agent_roles", "agent_brands", "platforms")

# HELPERS ---------------------------------------------------------------- #


def _is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def _wiring_problem(wiring: Any) -> Optional[str]:
    """Return what is wrong with the form of a `wiring` group, or None. Whether its items are known is for the baseline to say."""
    if not isinstance(wiring, dict):
        return f"{WIRING_KEY} must be an object"
    for key in WIRING_LISTS:
        if key in wiring and (not isinstance(wiring[key], list) or not all(isinstance(item, str) for item in wiring[key])):
            return f"{WIRING_KEY} {key} must be a list of text"
    return None


def _term_problem(term: Any, limits: dict) -> Optional[str]:
    """Return the first thing wrong with one term, or None. A meaning is checked against the limit `meaning_chars` when it is a whole number."""
    if not isinstance(term, dict):
        return "a term must be an object"
    if not _is_text(term.get("term")):
        return "term must be a text with something in it"
    if not _is_text(term.get("meaning")):
        return "meaning must be a text with something in it"
    limit = limits.get(MEANING_LIMIT)
    if isinstance(limit, int) and not isinstance(limit, bool) and len(term["meaning"]) > limit:
        return f"meaning is over the limit of {MEANING_LIMIT}"
    if "also" in term and (not isinstance(term["also"], list) or not all(_is_text(item) for item in term["also"])):
        return "also must be a list of text"
    if "see" in term and not _is_text(term["see"]):
        return "see must be a text with something in it"
    if WIRING_KEY in term:
        problem = _wiring_problem(term[WIRING_KEY])
        if problem:
            return problem
    if "metadata" in term and not isinstance(term["metadata"], dict):
        return "metadata must be an object"
    return None


def _term_fields(term: dict) -> dict:
    """Build the fields of a term, with the plain case for each missing field. The term itself is the entry's name."""
    return {
        "also": list(term.get("also", [])),
        "meaning": term["meaning"],
        "see": term.get("see", ""),
        WIRING_KEY: term.get(WIRING_KEY, {}),
        "metadata": term.get("metadata", {}),
    }


# CORE - GLOSSARY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of a glossary document and the problems found. A term with a problem is left out and the others stay."""
    path = Path(path)
    limits = limits if isinstance(limits, dict) else {}
    if path.suffix != DOCUMENT_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a JSON document"]
    document, problem = read_json_document(path)
    if problem:
        return [], [problem]
    if not isinstance(document, dict) or not isinstance(document.get(TERMS_KEY), list):
        return [], [f"the document must be an object with a list under {TERMS_KEY}"]
    entries: List[dict] = []
    problems: List[str] = []
    taken: set = set()
    for index, term in enumerate(document[TERMS_KEY]):
        name = term.get("term") if isinstance(term, dict) else None
        label = f"term {name}" if _is_text(name) else f"term at position {index + 1}"
        found = _term_problem(term, limits)
        if found is None and name in taken:
            found = "the term is used twice in the document"
        if found:
            problems.append(f"{label}: {found}")
            continue
        taken.add(name)
        entries.append({"name": name, "fields": _term_fields(term)})
    return entries, problems
