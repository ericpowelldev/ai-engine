"""Checks of option values: whole counts, numbers above zero, and filled texts."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import math

# CORE - NUMBER CHECKS ---------------------------------------------------------------- #


def is_count(value: object, minimum: int = 0) -> bool:
    """Tell whether a value is a whole number of at least the minimum. A true or false value is no number."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def is_positive_number(value: object) -> bool:
    """Tell whether a value is a finite number above zero, whole or not. A true or false value is no number."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    return math.isfinite(value) and value > 0


def is_filled_text(value: object) -> bool:
    """Tell whether a value is a text that is not empty."""
    return isinstance(value, str) and value != ""
