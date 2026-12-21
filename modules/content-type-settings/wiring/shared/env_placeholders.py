"""Fill each `{{ENV:<name>}}` in the texts of a settings object with the value of that env of the session. A placeholder that cannot be filled stays as written, with a problem."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import Any, Callable, List, Mapping

# CONSTANTS ---------------------------------------------------------------- #

ENV_PATTERN = re.compile(r"\{\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}\}")

# HELPERS ---------------------------------------------------------------- #


def _fill_text(text: str, values: Mapping[str, str], is_secret: Callable[[str], bool], problems: List[str]) -> str:
    """Fill the placeholders of one text, adding a problem for each env that is a secret or is not set."""

    def replace(match: "re.Match[str]") -> str:
        name = match.group(1)
        if is_secret(name):
            problems.append(f"the env {name} is a secret, whose value never goes into a settings file, so its placeholder stays")
            return match.group(0)
        if name not in values:
            problems.append(f"the env {name} is not set, so its placeholder stays")
            return match.group(0)
        return values[name]

    return ENV_PATTERN.sub(replace, text)


# CORE - ENV PLACEHOLDERS ---------------------------------------------------------------- #


def fill_envs(value: Any, values: Mapping[str, str], is_secret: Callable[[str], bool], problems: List[str]) -> Any:
    """Give a copy of a settings value with the placeholders of every text filled, keys included, at any depth."""
    if isinstance(value, str):
        return _fill_text(value, values, is_secret, problems)
    if isinstance(value, dict):
        return {fill_envs(key, values, is_secret, problems): fill_envs(item, values, is_secret, problems) for key, item in value.items()}
    if isinstance(value, list):
        return [fill_envs(item, values, is_secret, problems) for item in value]
    return value
