"""Hold the entry of a content-type: one valid item of content with its fields."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Optional

from lib.documents.routing import FILETYPES_KEY, WIRING_KEY

# TYPES ---------------------------------------------------------------- #


@dataclass
class Entry:
    """One valid entry: its name, the module key of the module it came from, its fields, and the absolute folder of its item, or None when the item is a file."""

    name: str
    module: str
    fields: dict = field(default_factory=dict)
    folder: Optional[str] = None

    def _wiring_list(self, key: str) -> List[str]:
        """Return the list under a key of the entry's `wiring` group, empty when there is none."""
        group = self.fields.get(WIRING_KEY)
        values = group.get(key) if isinstance(group, dict) else None
        return list(values) if isinstance(values, list) else []

    @property
    def agent_roles(self) -> List[str]:
        """The roles of agent that get the entry, empty for all."""
        return self._wiring_list("agent_roles")

    @property
    def agent_brands(self) -> List[str]:
        """The brands of agent that get the entry, empty for all."""
        return self._wiring_list("agent_brands")

    @property
    def platforms(self) -> List[str]:
        """The platforms that the entry needs, empty for all."""
        return self._wiring_list("platforms")

    @property
    def filetypes(self) -> List[str]:
        """The file patterns that the entry's work is recognized by, empty when it has none."""
        values = self.fields.get(FILETYPES_KEY)
        return list(values) if isinstance(values, list) else []


# CORE - ENTRY ROLES ---------------------------------------------------------------- #


def for_role(entries: Iterable[Entry], role: str) -> List[Entry]:
    """Give the entries for an agent role, in the order given: an entry that names no roles goes to every role."""
    return [entry for entry in entries if not entry.agent_roles or role in entry.agent_roles]


# CORE - ENTRY SOURCE ---------------------------------------------------------------- #


def entry_source(module_source: str, content_type: str, name: str) -> str:
    """Name the source of an issue about one entry: the source that names its module, its content-type, and its name."""
    return f"{module_source} {content_type}/{name}"
