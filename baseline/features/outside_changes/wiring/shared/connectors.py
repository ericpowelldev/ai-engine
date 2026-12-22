"""Connectors file of the outside changes for every brand: it compares the wired folder with the previous wiring's log, and reports each change that no handed claim covers as a wiring issue and as a part for the orientation report."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from lib.forms.handed import handed_forms, is_text
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, claim_covers, outside_changes_claim_problem
from lib.options.settings_file import OptionCheck, add_issue, check_options

from ...changes import CHANGE_ADDED, OutsideChange, find_outside_changes

# CONSTANTS ---------------------------------------------------------------- #

# The option of the baseline that holds the settings below.
OPTION = "outside_changes"
REPORT_PART_NAME = "outside-changes"
REPORT_HEADING = "Files of the wired folder changed outside the wiring:"

setting_checks = {
    "compare": OptionCheck(lambda value: isinstance(value, bool), "true or false"),
    "ignore": OptionCheck(lambda value: isinstance(value, list) and all(is_text(pattern) for pattern in value), "a list of texts"),
}

# HELPERS ---------------------------------------------------------------- #


def _change_issue(change: OutsideChange, issues) -> str:
    """Say in a sentence that a file was changed outside the wiring, naming the module that wrote it when the log names one."""
    text = f"the file {change.path} was {change.change} outside the wiring"
    if change.change != CHANGE_ADDED and change.module:
        text += f", and {issues.module_source(change.module)} wrote it"
    return text


def _report_text(changes: Sequence[OutsideChange]) -> str:
    """Write the part for the orientation report: a heading, then each change on a line of its own."""
    return "\n".join([REPORT_HEADING, *(f"- {change.path} ({change.change})" for change in changes)])


# CORE - REPORT ---------------------------------------------------------------- #


def report_outside_changes(context) -> None:
    """Report each change made outside the wiring that no claim covers, as a wiring issue, and hand them as one part for the orientation report. Nothing is compared while `compare` is false, and a setting of the wrong form takes its default, with a wiring issue."""
    claims, claim_problems = handed_forms(context.handoffs, OUTSIDE_CHANGES_CLAIM, outside_changes_claim_problem)
    for problem in claim_problems:
        add_issue(context, f"{problem}, so it claims nothing")
    stated = context.options.get(OPTION)
    checked = check_options(stated if isinstance(stated, dict) else {}, setting_checks, context.option_defaults[OPTION])
    for problem in checked.problems:
        add_issue(context, f"{OPTION}: {problem}")
    if not checked.values["compare"]:
        return
    changes = find_outside_changes(Path(context.writer.wired_folder), context.writer.previous_log, checked.values["ignore"])
    unclaimed = [change for change in changes if not any(claim_covers(claim, change.path) for claim in claims)]
    for change in unclaimed:
        add_issue(context, _change_issue(change, context.issues))
    if unclaimed:
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(REPORT_PART_NAME, _report_text(unclaimed)))


READ = [report_outside_changes]
