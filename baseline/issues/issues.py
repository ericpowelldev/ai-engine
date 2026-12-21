"""Collect wiring issues: each has a source and a message, and collecting never raises."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List, Optional

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Issue:
    """One wiring issue: where it came from and what it says."""

    source: str
    message: str


# CORE - ISSUES LIST ---------------------------------------------------------------- #


class Issues:
    """An ordered collection of wiring issues."""

    def __init__(self) -> None:
        self._items: List[Issue] = []

    def add(self, source: object, message: object) -> None:
        """Record an issue. Any value is accepted and shown as text."""
        self._items.append(Issue(str(source), str(message)))

    def extend(self, other: "Issues") -> None:
        """Record every issue of another collection, in its order."""
        self._items.extend(other._items)

    def as_dicts(self) -> List[dict]:
        """Return the issues as plain dictionaries with `source` and `message`."""
        return [{"source": item.source, "message": item.message} for item in self._items]

    def __iter__(self) -> Iterator[Issue]:
        return iter(list(self._items))

    def __len__(self) -> int:
        return len(self._items)


# CORE - MODULE TEXT ---------------------------------------------------------------- #


def module_text(folder: object, label: Optional[str]) -> str:
    """Give a module as a message names it: its folder, with its label in brackets when it has one."""
    return f"{folder} ({label})" if label else str(folder)
