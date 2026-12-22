"""Collect wiring issues: each has a source and a message, and collecting never raises. A module is named in a message by its folder and its label."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, Iterator, List, Optional

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Issue:
    """One wiring issue: where it came from and what it says."""

    source: str
    message: str


# CORE - ISSUES LIST ---------------------------------------------------------------- #


class Issues:
    """An ordered collection of wiring issues, each kept once."""

    def __init__(self) -> None:
        self._items: List[Issue] = []
        self._module_texts: Dict[str, str] = {}

    def add(self, source: object, message: object) -> None:
        """Record an issue, unless it is recorded already. Any value is accepted and shown as text."""
        issue = Issue(str(source), str(message))
        if issue not in self._items:
            self._items.append(issue)

    def name_modules(self, modules: Iterable[Any]) -> None:
        """Keep the text of each loaded module by its module key, so that `module_source` names a module by its folder and its label."""
        self._module_texts = module_texts(modules)

    def module_source(self, key: str) -> str:
        """Give the source that names a module in an issue: `module <folder> (<label>)` for a module named here, else `module <key>`."""
        return f"module {self._module_texts.get(key, key)}"

    def extend(self, other: "Issues") -> None:
        """Record every issue of another collection, in its order."""
        for issue in other:
            self.add(issue.source, issue.message)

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


def module_texts(modules: Iterable[Any]) -> Dict[str, str]:
    """Give the text of each module by its module key, for modules that each have a key, a folder, and a label."""
    return {module.key: module_text(module.folder, module.label) for module in modules}
