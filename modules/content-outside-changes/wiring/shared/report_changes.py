"""Read connector of content-outside-changes: compares the wired folder with the previous wiring's log, and reports each change that no handed claim covers as a wiring issue and as a part for the orientation report."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from lib.forms.handed import handed_forms, is_text
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, claim_covers, outside_changes_claim_problem
from lib.options.settings_file import OptionCheck, check_options

from .changes import CHANGE_ADDED, OutsideChange, find_outside_changes

# CONSTANTS ---------------------------------------------------------------- #

REPORT_PART_NAME = "outside-changes"
REPORT_HEADING = "Files of the wired folder changed outside the wiring:"

# The options of the module, each by its check.
OPTION_CHECKS = {
    "compare": OptionCheck(lambda value: isinstance(value, bool), "true or false"),
    "ignore": OptionCheck(lambda value: isinstance(value, list) and all(is_text(pattern) for pattern in value), "a list of texts"),
}

# HELPERS ---------------------------------------------------------------- #


def is_claimed(change: OutsideChange, claims: Sequence[dict]) -> bool:
    """Tell whether a handed claim covers the file of a change."""
    return any(claim_covers(claim, change.path) for claim in claims)


def change_issue(change: OutsideChange, issues) -> str:
    """Say in a sentence that a file was changed outside the wiring, naming the module that wrote it when the log names one."""
    text = f"the file {change.path} was {change.change} outside the wiring"
    if change.change != CHANGE_ADDED and change.module:
        text += f", and {issues.module_source(change.module)} wrote it"
    return text


def report_text(changes: Sequence[OutsideChange]) -> str:
    """Write the part for the orientation report: a heading, then each change on a line of its own."""
    return "\n".join([REPORT_HEADING, *(f"- {change.path} ({change.change})" for change in changes)])


# CORE - REPORT ---------------------------------------------------------------- #


def report_outside_changes(context) -> None:
    """Report each change made outside the wiring that no claim covers, as a wiring issue, and hand them as one part for the orientation report. Nothing is compared while the option `compare` is false, and an option of the wrong form takes its default, with a wiring issue."""
    source = context.issues.module_source(context.module_key)
    claims, claim_problems = handed_forms(context.handoffs, OUTSIDE_CHANGES_CLAIM, outside_changes_claim_problem)
    for problem in claim_problems:
        context.issues.add(source, f"{problem}, so it claims nothing")
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(source, problem)
    if not checked.values["compare"]:
        return
    wired_folder = Path(context.writer.wired_folder)
    previous = context.writer.previous_log
    unclaimed = [change for change in find_outside_changes(wired_folder, previous, checked.values["ignore"]) if not is_claimed(change, claims)]
    for change in unclaimed:
        context.issues.add(source, change_issue(change, context.issues))
    if unclaimed:
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(REPORT_PART_NAME, report_text(unclaimed)))
