"""Validator of the content-type `request-reminders`: reads one JSON document of reminders and returns one entry per valid reminder, named by the reminder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.documents.documents import read_json_document
from lib.documents.metadata import metadata_problem
from lib.documents.routing import ROUTING_LISTS, WIRING_KEY, count_limit, wiring_problem
from lib.forms.handed import is_text
from lib.names.names import is_valid_path_name
from lib.options.caps import cut_percent_in, soft_cap_warning

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_SUFFIX = ".json"
REMINDERS_KEY = "reminders"
TEXT_LIMIT = "text_chars"

# HELPERS ---------------------------------------------------------------- #


def _reminder_problem(reminder: Any) -> Optional[str]:
    """Return the first thing wrong with the form of one reminder, or None."""
    if not isinstance(reminder, dict):
        return "a reminder must be an object"
    name = reminder.get("name")
    if not isinstance(name, str) or not is_valid_path_name(name):
        return "name must be lowercase letters and digits joined by single hyphens"
    text = reminder.get("text")
    if not is_text(text):
        return "text must be a text with something in it"
    if len(text.strip().splitlines()) > 1:
        return "text must be one line"
    if WIRING_KEY in reminder:
        return wiring_problem(reminder[WIRING_KEY], ROUTING_LISTS)
    return None


def _text_warning(reminder: Any, limits: dict) -> Optional[str]:
    """Return the warning for a text over the cap `text_chars`, or None."""
    text = reminder.get("text") if isinstance(reminder, dict) else None
    return soft_cap_warning("text", len(text), count_limit(limits, TEXT_LIMIT), cut_percent_in(limits)) if isinstance(text, str) else None


def _reminder_fields(reminder: dict) -> dict:
    """Build the fields of a reminder, its text on its one line. The name is the entry's name."""
    return {
        "text": reminder["text"].strip(),
        WIRING_KEY: reminder.get(WIRING_KEY, {}),
    }


# CORE - REMINDER VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of a reminders document and the problems found. A reminder with a fault in its form is left out and the others stay. A text over its cap and a problem of the metadata are reported, and the reminder stays."""
    path = Path(path)
    limits = limits if isinstance(limits, dict) else {}
    if path.suffix != DOCUMENT_SUFFIX or not path.is_file():
        return [], [f"{path.name} is not a JSON document"]
    document, problem = read_json_document(path)
    if problem:
        return [], [problem]
    if not isinstance(document, dict) or not isinstance(document.get(REMINDERS_KEY), list):
        return [], [f"the document must be an object with a list under {REMINDERS_KEY}"]
    entries: List[dict] = []
    problems: List[str] = []
    taken: set = set()
    for index, reminder in enumerate(document[REMINDERS_KEY]):
        name = reminder.get("name") if isinstance(reminder, dict) else None
        label = f"reminder {name}" if is_text(name) else f"reminder at position {index + 1}"
        found = _reminder_problem(reminder)
        if found is None and name in taken:
            found = "the name is used twice in the document"
        warning = _text_warning(reminder, limits)
        warnings = [f"{label}: {warning}"] if warning else []
        if found:
            problems += [f"{label}: {found}", *warnings]
            continue
        problems += warnings
        found = metadata_problem(reminder)
        if found:
            problems.append(f"{label}: {found}")
        taken.add(name)
        entries.append({"name": name, "fields": _reminder_fields(reminder)})
    return entries, problems
