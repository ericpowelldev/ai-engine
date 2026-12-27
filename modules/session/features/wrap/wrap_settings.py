"""The settings file of the wrap: its name, the options that it carries, each with its check, and its reading.

The wiring writes the file into this module's folder of the wired folder, with the path of the transcript reader handed for the brand when there is one.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, NamedTuple, Optional, Tuple

from lib.forms.handed import is_text, text_of
from lib.options.number_checks import is_positive_number
from lib.options.settings_file import TRANSCRIPT_READER_KEY, OptionCheck, read_settings

# TYPES ---------------------------------------------------------------- #


class WrapSettings(NamedTuple):
    """What the wrap is told: the patterns of leftovers, the hours within which a change marks a thing as in use, and the path of the transcript reader, None without one."""

    leftover_patterns: Tuple[str, ...]
    in_use_hours: float
    transcript_reader: Optional[str]


# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "wrap.json"

LEFTOVER_PATTERNS = "leftover_patterns"
IN_USE_HOURS = "in_use_hours"

# The group of the module's options that holds those of the wrap.
OPTION_GROUP = "wrap"

# HELPERS ---------------------------------------------------------------- #


def is_name_pattern_list(value: Any) -> bool:
    """Tell whether a value is a list of patterns that each match a name, with no folder in it."""
    return isinstance(value, list) and all(is_text(item) and "/" not in item and "\\" not in item for item in value)


# The options of the module that the settings file carries, each with its check.
OPTION_CHECKS = {
    IN_USE_HOURS: OptionCheck(is_positive_number, "a number of hours above zero"),
    LEFTOVER_PATTERNS: OptionCheck(is_name_pattern_list, "a list of name patterns with no folder in them"),
}

# CORE - SETTINGS READING ---------------------------------------------------------------- #


def read_wrap_settings(path: Path) -> Optional[WrapSettings]:
    """Read the wrap's settings file, or give None when it is missing or not of its form."""
    checks = {name: option.passes for name, option in OPTION_CHECKS.items()}
    values = read_settings(path, checks)
    if values is None:
        return None
    reader = read_settings(path, {TRANSCRIPT_READER_KEY: is_text})
    return WrapSettings(tuple(values[LEFTOVER_PATTERNS]), values[IN_USE_HOURS], text_of(reader or {}, TRANSCRIPT_READER_KEY) or None)
