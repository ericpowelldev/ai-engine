"""Write a value that JSON or an env file states as the text that stands for it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Any

# CONSTANTS ---------------------------------------------------------------- #

# The text of `true` and of `false`, each with the value that it stands for.
BOOLEAN_TEXTS = {"false": False, "true": True}

# CORE - VALUE TEXT ---------------------------------------------------------------- #


def value_text(value: Any) -> str:
    """Write a value as text: a text as it is, any other value in JSON's form, so `true` and `false` in lowercase."""
    return value if isinstance(value, str) else json.dumps(value)
