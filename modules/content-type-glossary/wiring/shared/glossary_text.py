"""Hand connector: hands the routed terms for the main agent, whole, as the part `glossary` of the orientation report and the terms for workers as a part for a worker, one line per term, and reports each `see` that names no entry of the content-type that the option `see_content_type` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.content.entry import entry_source, for_role
from baseline.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "glossary"
GLOSSARY_PART_NAME = "glossary"
SEE_CONTENT_TYPE_OPTION = "see_content_type"

# HELPERS ---------------------------------------------------------------- #


def terms_for_role(entries: Sequence, role: str) -> List:
    """Give the terms for an agent role, in name order: a term with no roles goes to every role."""
    return sorted(for_role(entries, role), key=lambda entry: entry.name)


def term_line(entry) -> str:
    """Write one term as a line: the term, its other forms, its meaning, and the entry it points to."""
    fields = entry.fields
    also = f" (also: {', '.join(fields['also'])})" if fields["also"] else ""
    see = f" (see: {fields['see']})" if fields["see"] else ""
    return f"- {entry.name}{also}: {fields['meaning']}{see}"


def term_lines(terms: Sequence) -> str:
    """Write terms as lines, one each, in the order given."""
    return "\n".join(term_line(entry) for entry in terms)


def report_unknown_see(context, entries: Sequence) -> None:
    """Report each term whose `see` names no entry of the content-type that the option names, only when the option names one and the routed content holds it."""
    see_type = context.options.get(SEE_CONTENT_TYPE_OPTION)
    if not see_type or see_type not in context.content:
        return
    known = {entry.name for entry in context.content[see_type]}
    for entry in sorted(entries, key=lambda item: item.name):
        see = entry.fields["see"]
        if see and see not in known:
            context.issues.add(entry_source(context.issues.module_source(entry.module), CONTENT_TYPE, entry.name), f"the term {entry.name} points to {see}, which names no entry of {see_type}")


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
    """Check the routed terms' pointers, then hand the terms for the main agent and for workers."""
    entries = context.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    report_unknown_see(context, entries)
    hand_main_terms(context, entries)
    hand_worker_terms(context, entries)
