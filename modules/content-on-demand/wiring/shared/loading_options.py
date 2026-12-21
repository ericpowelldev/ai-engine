"""The options of loading on demand in effect: each option that has the wrong form is a wiring issue and keeps its default, and the guard is off without the loaded log."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Callable, Dict

from lib.forms.handed import is_text
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

FILE_POINTERS = "file_pointers"
GUARD = "guard"
LOADED_LOG = "loaded_log"
LOADED_LOG_KEEP_DAYS = "loaded_log_keep_days"
POINTER_LINE = "pointer_line"
PROMPT_LINE = "prompt_line"
PROMPT_LINE_TEXT = "prompt_line_text"

TRUE_OR_FALSE = OptionCheck(lambda value: isinstance(value, bool), "true or false")
TEXT_WITH_SOMETHING = OptionCheck(is_text, "a text with something in it")

# The check of each option.
OPTION_CHECKS: Dict[str, OptionCheck] = {
    FILE_POINTERS: TRUE_OR_FALSE,
    GUARD: TRUE_OR_FALSE,
    LOADED_LOG: TRUE_OR_FALSE,
    LOADED_LOG_KEEP_DAYS: OptionCheck(lambda value: is_count(value, 1), "a whole number above zero"),
    POINTER_LINE: TEXT_WITH_SOMETHING,
    PROMPT_LINE: TRUE_OR_FALSE,
    PROMPT_LINE_TEXT: TEXT_WITH_SOMETHING,
}

# CORE - OPTIONS IN EFFECT ---------------------------------------------------------------- #


def options_in_effect(options: Dict[str, Any], defaults: Dict[str, Any], report: Callable[[str], None]) -> Dict[str, Any]:
    """Give each option in effect: its value, or its default with an issue when the value has the wrong form. The guard needs the loaded log, so without it the guard is off with an issue."""
    checked = check_options(options, OPTION_CHECKS, defaults)
    for problem in checked.problems:
        report(problem)
    effect = dict(checked.values)
    if effect[GUARD] and not effect[LOADED_LOG]:
        report(f"the option {GUARD} needs the option {LOADED_LOG}, so the guard is off")
        effect[GUARD] = False
    return effect


def context_options(context, reports: bool = False) -> Dict[str, Any]:
    """Give the options in effect for a connector. Only the connector that reports passes each issue on as the module's, so that an issue is reported once per wiring."""

    def report(message: str) -> None:
        """Report one issue of the options when this connector reports."""
        if reports:
            context.issues.add(context.issues.module_source(context.module_key), message)

    return options_in_effect(context.options, context.option_defaults, report)
