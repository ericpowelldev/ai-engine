"""Hand connector: hands the routed terms as a piece of the always-on text for the main agent and as a part for a worker, one line per term, and reports each `see` that names no entry of the content-type that the option `see_content_type` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from lib.forms.always_on_text import ALWAYS_ON_TEXT, always_on_text_problem, build_always_on_text
from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "glossary"
MAIN_ROLE = "main"
WORKERS_ROLE = "workers"
GLOSSARY_HEADING = "## Glossary"
PLACE_OPTION = "place"
SEE_CONTENT_TYPE_OPTION = "see_content_type"

# HELPERS ---------------------------------------------------------------- #


def terms_for_role(entries: Sequence, role: str) -> List:
    """Give the terms for an agent role, in name order: a term with no roles goes to every role."""
    kept = [entry for entry in entries if not entry.agent_roles or role in entry.agent_roles]
    return sorted(kept, key=lambda entry: entry.name)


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
            context.issues.add(f"module {entry.module} {CONTENT_TYPE}/{entry.name}", f"the term {entry.name} points to {see}, which names no entry of {see_type}")


def hand_main_terms(context, entries: Sequence) -> None:
    """Hand the terms for the main agent under a heading as a piece of the always-on text, or report an option `place` that is no whole number."""
    terms = terms_for_role(entries, MAIN_ROLE)
    if not terms:
        return
    value = build_always_on_text(f"{GLOSSARY_HEADING}\n\n{term_lines(terms)}", context.options.get(PLACE_OPTION), CONTENT_TYPE)
    if always_on_text_problem(value):
        context.issues.add(f"module {context.module}", f"the option {PLACE_OPTION} is not a whole number, so the glossary is not handed as always-on text")
        return
    context.handoffs.hand(ALWAYS_ON_TEXT, value)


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
