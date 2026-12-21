"""Last connector of content-scoring: reads the handed metadata of entries and reports each flag as a wiring issue."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import datetime

from lib.forms.entry_metadata import ENTRY_METADATA, entry_metadata_problem
from lib.forms.handed import handed_forms

from . import flags

# CONSTANTS ---------------------------------------------------------------- #

SOURCE_NAME = "module content-scoring"

# CORE - SCORE ENTRIES ---------------------------------------------------------------- #


def score_entries(context) -> None:
    """Report each flag of each handed entry's metadata, and each handed value that is not in the form. Options that cannot be used are reported, and then nothing is scored."""
    entries, form_problems = handed_forms(context.handoffs, ENTRY_METADATA, entry_metadata_problem)
    for problem in form_problems:
        context.issues.add(SOURCE_NAME, f"{problem}, so it is skipped")
    problems = flags.option_problems(context.options)
    for problem in problems:
        context.issues.add(SOURCE_NAME, f"{problem}, so no entry is scored")
    if problems:
        return
    today = datetime.date.today()
    for entry in entries:
        for flag in flags.flags_of(entry, context.options, today):
            context.issues.add(SOURCE_NAME, flag)
