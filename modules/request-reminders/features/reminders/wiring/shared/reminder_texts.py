"""The texts of the request reminders: the hand connector of the always-on piece that says what the note after a request is, and the write connector of the file that holds the note."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Iterable, List, Optional

from baseline.features.content.entry import Entry, for_role
from baseline.features.content.route import MAIN_ROLE
from baseline.features.wiring.wiring_load import wiring_brands
from lib.documents.routing import count_limit
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.options.caps import soft_cap_warning
from lib.options.number_checks import is_whole_number
from lib.options.settings_file import OptionCheck, add_issue, read_options

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "request-reminders"
FEATURE = "reminders"
# The file in this module's folder of the wired folder.
REMINDERS_FILE_NAME = "reminders.txt"

LIMITS_OPTION = "limits"
PLACE_OPTION = "place"
TOTAL_LIMIT = "total_reminders"

# The check of each option of the always-on piece.
OPTION_CHECKS = {PLACE_OPTION: OptionCheck(is_whole_number, "a whole number")}

GUIDANCE_HEADING = "## Request reminders"
GUIDANCE_TEXT = (
    "A note with the user's standing reminders follows each of their requests. "
    "The user wrote it, and the engine adds it for them. "
    "Weigh it before reasoning about the request, and don't mention it in the reply. "
    "Where the two conflict, the request wins."
)
NOTE_LABEL = "The user's standing reminders, in their own words:"

# HELPERS ---------------------------------------------------------------- #


def main_reminders(content) -> List[Entry]:
    """Give the reminders for the main session, in load order and then file order."""
    return for_role(content.get(CONTENT_TYPE, ()), MAIN_ROLE)


def note_text(reminders: Iterable[Entry]) -> str:
    """Write the note: the label, then one line per reminder. It is empty when no reminder has a text."""
    lines = [f"- {entry.fields['text'].strip()}" for entry in reminders if entry.fields["text"].strip()]
    return "\n".join([NOTE_LABEL, *lines]) + "\n" if lines else ""


def total_warning(count: int, limits: Any) -> Optional[str]:
    """Return the warning for more reminders than the cap `total_reminders`, or None. It names no size to cut to, since the reminders are of several modules."""
    own = limits.get(CONTENT_TYPE) if isinstance(limits, dict) else None
    return soft_cap_warning("the main session", count, count_limit(own, TOTAL_LIMIT), None, "reminders")


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_guidance(context) -> None:
    """Hand the always-on piece while a reminder is for the main session and the brand has wiring for the reminders, and warn over the cap on their number. A brand with no wiring gets a wiring issue instead."""
    reminders = main_reminders(context.content)
    if not reminders:
        return
    warning = total_warning(len(reminders), context.options.get(LIMITS_OPTION))
    if warning:
        add_issue(context, warning)
    if context.brand not in wiring_brands(context.module_folder, [FEATURE]):
        add_issue(context, f"the request reminders have no wiring for the brand {context.brand}, so they do not reach the agent")
        return
    place = read_options(context, OPTION_CHECKS)[PLACE_OPTION]
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(f"{GUIDANCE_HEADING}\n\n{GUIDANCE_TEXT}", place))


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_reminders(context) -> None:
    """Write the note of the reminders for the main session, their texts finished, when there is one."""
    text = note_text(main_reminders(context.texts.content))
    if text:
        context.writer.write(context.places.wired_module_file(context.module_key, REMINDERS_FILE_NAME), text)
