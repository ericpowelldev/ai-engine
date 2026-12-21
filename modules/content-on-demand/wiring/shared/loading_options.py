"""The options of loading on demand in effect: each option that has the wrong form is a wiring issue and keeps its default, and the guard is off without the loaded log."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Tuple

from lib.options.number_checks import is_count, is_filled_text

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FILE = Path(__file__).resolve().parents[2] / "module.json"

FILE_POINTERS = "file_pointers"
GUARD = "guard"
LOADED_LOG = "loaded_log"
LOADED_LOG_KEEP_DAYS = "loaded_log_keep_days"
POINTER_LINE = "pointer_line"
PROMPT_LINE = "prompt_line"
PROMPT_LINE_TEXT = "prompt_line_text"

# The check of each option, with the words of its issue when the value fails it.
CHECKS: Dict[str, Tuple[Callable[[Any], bool], str]] = {
    FILE_POINTERS: (lambda value: isinstance(value, bool), "must be true or false"),
    GUARD: (lambda value: isinstance(value, bool), "must be true or false"),
    LOADED_LOG: (lambda value: isinstance(value, bool), "must be true or false"),
    LOADED_LOG_KEEP_DAYS: (lambda value: is_count(value, 1), "must be a whole number of days, 1 or more"),
    POINTER_LINE: (is_filled_text, "must be a text with something in it"),
    PROMPT_LINE: (lambda value: isinstance(value, bool), "must be true or false"),
    PROMPT_LINE_TEXT: (is_filled_text, "must be a text with something in it"),
}

# HELPERS ---------------------------------------------------------------- #


def declared_defaults() -> Dict[str, Any]:
    """Read the default of each option from the module's `module.json`, which owns them."""
    return json.loads(MODULE_FILE.read_text(encoding="utf-8"))["options"]


# CORE - OPTIONS IN EFFECT ---------------------------------------------------------------- #


def options_in_effect(options: Dict[str, Any], defaults: Dict[str, Any], report: Callable[[str], None]) -> Dict[str, Any]:
    """Give each option in effect: its value, or its default with an issue when the value has the wrong form. The guard needs the loaded log, so without it the guard is off with an issue."""
    effect: Dict[str, Any] = {}
    for name, (check, words) in CHECKS.items():
        value = options.get(name, defaults[name])
        if check(value):
            effect[name] = value
        else:
            report(f"the option {name} {words}, so its default applies")
            effect[name] = defaults[name]
    if effect[GUARD] and not effect[LOADED_LOG]:
        report(f"the option {GUARD} needs the option {LOADED_LOG}, so the guard is off")
        effect[GUARD] = False
    return effect


def context_options(context, reports: bool = False) -> Dict[str, Any]:
    """Give the options in effect for a connector. Only the connector that reports passes each issue on as the module's, so that an issue is reported once per wiring."""

    def report(message: str) -> None:
        """Report one issue of the options when this connector reports."""
        if reports:
            context.issues.add(f"module {context.module}", message)

    return options_in_effect(context.options, declared_defaults(), report)
