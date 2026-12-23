"""Write connector: hands the routed terms, their texts finished by the content steps, for the main agent, whole, as the part `glossary` of the orientation report and the terms for workers as a part for a worker, one line per term, and warns over the limit on the whole of each."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from baseline.features.content.entry import for_role
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.worker_part import WORKER_PART, build_worker_part
from lib.options.caps import cut_percent_in, soft_cap_warning
from lib.options.limits import GENERAL_LIMITS
from lib.options.settings_file import add_issue

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "glossary"
GLOSSARY_PART_NAME = "glossary"
TOTAL_LIMIT = "total"

# The agent roles that the terms are for, as a warning names them.
MAIN_ROLE_TEXT = "the main session"
WORKERS_ROLE_TEXT = "workers"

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


def total_warnings(texts: Dict[str, str], cap: Optional[int], cut_percent: Optional[int]) -> List[str]:
    """Give the warning for each distinct text over the limit on the whole glossary, naming every agent role that is handed it. An empty text is not handed."""
    roles: Dict[str, List[str]] = {}
    for role, text in texts.items():
        if text:
            roles.setdefault(text, []).append(role)
    warnings = (soft_cap_warning(f"the glossary for {' and for '.join(names)}", len(text), cap, cut_percent) for text, names in roles.items())
    return [warning for warning in warnings if warning]


def hand_main_terms(context, entries: Sequence) -> str:
    """Hand every term for the main agent as the text part `glossary` of the orientation report, and give the text handed, or an empty one."""
    text = term_lines(terms_for_role(entries, MAIN_ROLE))
    if text:
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(GLOSSARY_PART_NAME, text))
    return text


def hand_worker_terms(context, entries: Sequence) -> str:
    """Hand the terms for workers as one part for a worker, and give the text handed, or an empty one."""
    text = term_lines(terms_for_role(entries, WORKERS_ROLE))
    if text:
        context.handoffs.hand(WORKER_PART, build_worker_part(CONTENT_TYPE, text))
    return text


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_glossary(context) -> None:
    """Hand the routed terms, their texts finished, for the main agent and for workers, and warn over the limit on the whole of each."""
    entries = context.texts.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    texts = {MAIN_ROLE_TEXT: hand_main_terms(context, entries), WORKERS_ROLE_TEXT: hand_worker_terms(context, entries)}
    for warning in total_warnings(texts, context.limits[CONTENT_TYPE][TOTAL_LIMIT], cut_percent_in(context.limits[GENERAL_LIMITS])):
        add_issue(context, warning)
