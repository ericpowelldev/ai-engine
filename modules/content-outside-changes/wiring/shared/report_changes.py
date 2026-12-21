"""Read connector of content-outside-changes: compares the wired folder with the previous wiring's log, and reports each change that no handed claim covers as a wiring issue and as a part for the orientation report."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Mapping, Sequence

from lib.forms.handed import handed_forms
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, claim_covers, outside_changes_claim_problem

from .changes import CHANGE_ADDED, OutsideChange, find_outside_changes

# CONSTANTS ---------------------------------------------------------------- #

SOURCE_FORM = "module {module}"
REPORT_PART_NAME = "outside-changes"
REPORT_HEADING = "Files of the wired folder changed outside the wiring:"

# HELPERS ---------------------------------------------------------------- #


def option_problems(options: Mapping[str, Any]) -> List[str]:
    """List every problem of the options of the module, or none when they can be used."""
    problems: List[str] = []
    if not isinstance(options.get("compare"), bool):
        problems.append("compare must be true or false")
    ignore = options.get("ignore")
    if not (isinstance(ignore, list) and all(isinstance(pattern, str) and pattern for pattern in ignore)):
        problems.append("ignore must be a list of patterns")
    return problems


def is_claimed(change: OutsideChange, claims: Sequence[dict]) -> bool:
    """Tell whether a handed claim covers the file of a change."""
    return any(claim_covers(claim, change.path) for claim in claims)


def change_issue(change: OutsideChange) -> str:
    """Say in a sentence that a file was changed outside the wiring, naming the module that wrote it when the log names one."""
    text = f"the file {change.path} was {change.change} outside the wiring"
    if change.change != CHANGE_ADDED and change.module:
        text += f", and module {change.module} wrote it"
    return text


def report_text(changes: Sequence[OutsideChange]) -> str:
    """Write the part for the orientation report: a heading, then each change on a line of its own."""
    return "\n".join([REPORT_HEADING, *(f"- {change.path} ({change.change})" for change in changes)])


# CORE - REPORT ---------------------------------------------------------------- #


def report_outside_changes(context) -> None:
    """Report each change made outside the wiring that no claim covers, as a wiring issue, and hand them as one part for the orientation report. Nothing is compared while the option `compare` is false, and options that cannot be used are reported."""
    source = SOURCE_FORM.format(module=context.module)
    claims, claim_problems = handed_forms(context.handoffs, OUTSIDE_CHANGES_CLAIM, outside_changes_claim_problem)
    for problem in claim_problems:
        context.issues.add(source, f"{problem}, so it claims nothing")
    problems = option_problems(context.options)
    for problem in problems:
        context.issues.add(source, f"{problem}, so nothing is compared")
    if problems or not context.options["compare"]:
        return
    wired_folder = Path(context.writer.wired_folder)
    previous = context.writer.previous_log
    unclaimed = [change for change in find_outside_changes(wired_folder, previous, context.options["ignore"]) if not is_claimed(change, claims)]
    for change in unclaimed:
        context.issues.add(source, change_issue(change))
    if unclaimed:
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(REPORT_PART_NAME, report_text(unclaimed)))
