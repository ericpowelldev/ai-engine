"""Fill `{{ENV:<name>}}` in the values of a profile, at any depth and never in a key. A value whose env has no value is left out, and so is one that names a secret."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, List, Optional

from baseline.features.issues.issues import Issues
from baseline.features.placeholders.placeholders import ENV_PATTERN
from baseline.features.profiles.env_file import EnvValue
from baseline.features.profiles.envs import ResolvedEnvs
from lib.documents.value_text import value_text

# CONSTANTS ---------------------------------------------------------------- #

# What filling gives for a value that is left out.
LEFT_OUT = object()

# The two flags as the real environment writes them, in any case.
FLAG_TEXTS = {"false": False, "true": True}

# HELPERS ---------------------------------------------------------------- #


def _number_of(text: str) -> Optional[EnvValue]:
    """Read a text as a whole number or a finite number, or give None."""
    for read in (int, float):
        try:
            number = read(text)
            return number if math.isfinite(number) else None
        except ValueError:
            continue
        except OverflowError:
            return None
    return None


def _wanted_type(replaced: Any) -> str:
    """Name the type that a text of the real environment is converted to for the value it replaces, or give an empty text when it stays a text."""
    if isinstance(replaced, bool):
        return "true or false"
    return "a number" if isinstance(replaced, (int, float)) else ""


def env_names_in(value: Any) -> List[str]:
    """List the envs that the texts of a value name, at any depth, each once in the order they stand."""
    if isinstance(value, str):
        return list(dict.fromkeys(ENV_PATTERN.findall(value)))
    children = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    return list(dict.fromkeys(name for child in children for name in env_names_in(child)))


# CORE - ENV FILLING ---------------------------------------------------------------- #


@dataclass(frozen=True)
class EnvFiller:
    """Fills the values of one profile's file from the envs, with each problem as an issue of that file."""

    envs: ResolvedEnvs
    file: str
    issues: Issues

    def fill(self, value: Any, place: str, replaced: Any = None) -> Any:
        """Give a value with its placeholders filled, or `LEFT_OUT`. `place` names the value in an issue, and `replaced` is the value it is laid over, whose type a text of the real environment takes."""
        if isinstance(value, str):
            return self._fill_text(value, place, replaced)
        if isinstance(value, list):
            return self._fill_list(value, place)
        if isinstance(value, dict):
            return self._fill_object(value, place, replaced)
        return value

    def _fill_text(self, text: str, place: str, replaced: Any) -> Any:
        """Fill a text: one that is only a placeholder takes the env's value with its type, and any other takes each value as text."""
        whole = ENV_PATTERN.fullmatch(text.strip())
        if whole:
            return self._typed_value(whole.group(1), place, replaced)
        values = {name: self._value_of(name, place) for name in env_names_in(text)}
        if any(value is LEFT_OUT for value in values.values()):
            return LEFT_OUT
        return ENV_PATTERN.sub(lambda match: value_text(values[match.group(1)]), text)

    def _fill_list(self, items: list, place: str) -> Any:
        """Fill each item of a list, which is left out whole when any part of an item is."""
        filled = [self._fill_whole(item, place) for item in items]
        return LEFT_OUT if any(item is LEFT_OUT for item in filled) else filled

    def _fill_whole(self, value: Any, place: str) -> Any:
        """Fill a value inside a list, where an object is left out whole when any part of it is."""
        if not isinstance(value, dict):
            return self.fill(value, place)
        filled = {key: self._fill_whole(item, f"{place}.{key}") for key, item in value.items()}
        return LEFT_OUT if any(item is LEFT_OUT for item in filled.values()) else filled

    def _fill_object(self, value: dict, place: str, replaced: Any) -> Any:
        """Fill each value of an object, without those left out, and leave out the object when that takes its last one."""
        beneath = replaced if isinstance(replaced, dict) else {}
        filled = {key: self.fill(item, f"{place}.{key}", beneath.get(key)) for key, item in value.items()}
        kept = {key: item for key, item in filled.items() if item is not LEFT_OUT}
        return LEFT_OUT if value and not kept else kept

    def _value_of(self, name: str, place: str) -> Any:
        """Give the value of an env, or `LEFT_OUT` for a secret or an env that is not set, each with an issue, and for an empty one."""
        if name in self.envs.secrets:
            self.issues.add(self.file, f"{place}: the env {name} is a secret and is never filled in, so the value is left out")
            return LEFT_OUT
        value = self.envs.value_of(name)
        if value is None:
            self.issues.add(self.file, f"{place}: the env {name} is not set, so the value is left out")
        return LEFT_OUT if value is None or value == "" else value

    def _typed_value(self, name: str, place: str, replaced: Any) -> Any:
        """Give the value of an env that fills a whole value, a text of the real environment converted to the type of the value it replaces, or left out with an issue."""
        value = self._value_of(name, place)
        wanted = _wanted_type(replaced)
        if value is LEFT_OUT or not wanted or not self.envs.is_from_environment(name):
            return value
        converted = FLAG_TEXTS.get(value.strip().lower()) if isinstance(replaced, bool) else _number_of(value)
        if converted is None:
            self.issues.add(self.file, f"{place}: the env {name} of the environment is not {wanted}, so the value is left out")
            return LEFT_OUT
        return converted
