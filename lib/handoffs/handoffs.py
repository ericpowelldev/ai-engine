"""Reading a value that a module handed to another, by its name and the keys it must hold."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional, Tuple

# HELPERS ---------------------------------------------------------------- #


def _is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value)


# CORE - HANDED OBJECTS ---------------------------------------------------------------- #


def handed_object(handoffs, name: str, keys: Tuple[str, ...] = (), text_keys: Tuple[str, ...] = ()) -> Tuple[Optional[dict], Optional[str]]:
    """Give the first value handed under a name that is an object holding every key of `keys` and each key of `text_keys` as a text with something in it, with no problem, or no value and the problem. `handoffs` is anything with `get(name)` that lists the values handed."""
    for value in handoffs.get(name) or ():
        if not isinstance(value, dict):
            continue
        if not all(key in value for key in keys):
            continue
        if all(_is_text(value.get(key)) for key in text_keys):
            return value, None
    needed = ", ".join(tuple(keys) + tuple(text_keys))
    detail = f"is missing or has no {needed}" if needed else "is missing"
    return None, f"the handoff {name} {detail}"
