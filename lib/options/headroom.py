"""The headroom of a limit or a budget: how far below the limit a check acts, as a percentage held in an option."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Union

from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

PERCENT = 100

# The words that say what a usable headroom is, for a module's problem texts.
HEADROOM_PERCENT_TEXT = f"a whole number from 0 to {PERCENT - 1}"

# CORE - HEADROOM ---------------------------------------------------------------- #


def is_headroom_percent(value: object) -> bool:
    """Tell whether a value is a usable headroom: a whole number of at least 0 and below 100."""
    return is_count(value, 0) and value < PERCENT


def with_headroom(limit: Union[int, float], percent: int) -> Union[int, float]:
    """Give a limit less its headroom: `limit * (100 - percent) / 100`, rounded down to a whole number when the limit is a whole number."""
    if isinstance(limit, int):
        return limit * (PERCENT - percent) // PERCENT
    return limit * (PERCENT - percent) / PERCENT
