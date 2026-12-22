"""Write connector: hands the routed terms, their texts finished by the content steps, for the main agent, whole, as the part `glossary` of the orientation report and the terms for workers as a part for a worker, one line per term."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.features.content.entry import for_role
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "glossary"
GLOSSARY_PART_NAME = "glossary"

# HELPERS ---------------------------------------------------------------- #


def terms_for_role(entries: Sequence, role: str) -> List:
    """Give the terms for an agent role, in name order: a term with no roles goes to every role."""
    return sorted(for_role(entries, role), key=lambda entry: entry.name)


def term_line(entry) -> str:
    """Write one term as a line: the term, its other forms, and its meaning."""
    fields = entry.fields
    also = f" (also: {', '.join(fields['also'])})" if fields["also"] else ""
    return f"- {entry.name}{also}: {fields['meaning']}"


def term_lines(terms: Sequence) -> str:
    """Write terms as lines, one each, in the order given."""
    return "\n".join(term_line(entry) for entry in terms)


def hand_main_terms(context, entries: Sequence) -> None:
    """Hand every term for the main agent as the text part `glossary` of the orientation report."""
    terms = terms_for_role(entries, MAIN_ROLE)
    if terms:
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(GLOSSARY_PART_NAME, term_lines(terms)))


def hand_worker_terms(context, entries: Sequence) -> None:
    """Hand the terms for workers as one part for a worker."""
    terms = terms_for_role(entries, WORKERS_ROLE)
    if terms:
        context.handoffs.hand(WORKER_PART, build_worker_part(CONTENT_TYPE, term_lines(terms)))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_glossary(context) -> None:
    """Hand the routed terms, their texts finished, for the main agent and for workers."""
    entries = context.texts.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    hand_main_terms(context, entries)
    hand_worker_terms(context, entries)
