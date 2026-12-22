"""The check of the name of a session's value."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.sessions.values import is_valid_value_name

from ..session_target import TargetError

# CORE - VALUE NAME ---------------------------------------------------------------- #


def require_value_name(name: str) -> None:
    """Raise TargetError when a value's name is not valid."""
    if not is_valid_value_name(name):
        raise TargetError(f"{name!r} is not a value name (lower case letters, digits, hyphens, and underscores)")
