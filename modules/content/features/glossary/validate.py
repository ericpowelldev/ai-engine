"""Validator of the content-type `glossary`: reads one JSON glossary document and returns one entry per valid term, named by the term."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document
from lib.documents.metadata import metadata_problem
from lib.documents.routing import ROUTING_LISTS, WIRING_KEY, count_limit, wiring_problem
from lib.forms.handed import is_text
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_SUFFIX = ".json"
MEANING_LIMIT = "meaning_chars"
TERMS_KEY = "terms"

# HELPERS ---------------------------------------------------------------- #


def _term_problem(term: Any) -> Optional[str]:
    """Return the first thing wrong with the form of one term, or None."""
    if not isinstance(term, dict):
        return "a term must be an object"
    if not is_text(term.get("term")):
        return "term must be a text with something in it"
    if not is_text(term.get("meaning")):
        return "meaning must be a text with something in it"
    if "also" in term and (not isinstance(term["also"], list) or not all(is_text(item) for item in term["also"])):
        return "also must be a list of text"
    if WIRING_KEY in term:
        problem = wiring_problem(term[WIRING_KEY], ROUTING_LISTS)
        if problem:
            return problem
    return None


def _meaning_warning(term: Any, limits: dict) -> Optional[str]:
    """Return the warning for a meaning over the cap `meaning_chars`, or None."""
    meaning = term.get("meaning") if isinstance(term, dict) else None
    return soft_cap_warning("meaning", len(meaning), count_limit(limits, MEANING_LIMIT), cut_percent_in(limits)) if isinstance(meaning, str) else None


def _term_fields(term: dict) -> dict:
    """Build the fields of a term, with the plain case for each missing field. The term itself is the entry's name."""
    return {
        "also": list(term.get("also", [])),
        "meaning": term["meaning"],
        WIRING_KEY: term.get(WIRING_KEY, {}),
    }


# CORE - GLOSSARY VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of a glossary document and the problems found. A term with a fault in its form is left out and the others stay. A meaning over its cap and a problem of the metadata are reported, and the term stays."""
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
        label = f"term {name}" if is_text(name) else f"term at position {index + 1}"
        found = _term_problem(term)
        if found is None and name in taken:
            found = "the term is used twice in the document"
        warning = _meaning_warning(term, limits)
        warnings = [f"{label}: {warning}"] if warning else []
        if found:
            problems += [f"{label}: {found}", *warnings]
            continue
        problems += warnings
        found = metadata_problem(term)
        if found:
            problems.append(f"{label}: {found}")
        taken.add(name)
        entries.append({"name": name, "fields": _term_fields(term)})
    return entries, problems
