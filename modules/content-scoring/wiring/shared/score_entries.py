"""Last connector of content-scoring: reads the handed metadata of entries and reports each flag as a wiring issue."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import datetime

from lib.forms.entry_metadata import ENTRY_METADATA, entry_metadata_problem
from lib.forms.handed import handed_forms
from lib.options.settings_file import check_options

from . import flags

# CORE - SCORE ENTRIES ---------------------------------------------------------------- #


def score_entries(context) -> None:
    """Report each flag of each handed entry's metadata, and each handed value that is not in the form. An option of the wrong form takes its default, with a wiring issue."""
    entries, form_problems = handed_forms(context.handoffs, ENTRY_METADATA, entry_metadata_problem)
    for problem in form_problems:
        context.issues.add(context.issues.module_source(context.module_key), f"{problem}, so it is skipped")
    checked = check_options(context.options, flags.OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(context.issues.module_source(context.module_key), problem)
    today = datetime.date.today()
    for entry in entries:
        for flag in flags.flags_of(entry, checked.values, today):
            context.issues.add(context.issues.module_source(context.module_key), flag)
