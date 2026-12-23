"""Checks of the values of options and limits: whole counts, and numbers above zero."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import math

# CORE - NUMBER CHECKS ---------------------------------------------------------------- #


def is_number(value: object) -> bool:
    """Tell whether a value is a whole or fractional number. A true or false value is no number."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_whole_number(value: object) -> bool:
    """Tell whether a value is a whole number, negative or not. A true or false value is no number."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_count(value: object, minimum: int = 0) -> bool:
    """Tell whether a value is a whole number of at least the minimum. A true or false value is no number."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def is_positive_number(value: object) -> bool:
    """Tell whether a value is a finite number above zero, whole or not. A true or false value is no number."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    return math.isfinite(value) and value > 0
