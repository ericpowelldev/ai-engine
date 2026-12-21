"""The routed entries of the content-type `activities`: the entries for an agent role, grouped by activity, and the fields of an activity whose entries come from several modules."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List, Sequence

from baseline.content.entry import Entry

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "activities"
MAIN_ROLE = "main"
WORKERS_ROLE = "workers"

# HELPERS ---------------------------------------------------------------- #


def activity_of(entry: Entry) -> dict:
    """Give the `activity` field of an entry."""
    return entry.fields["activity"]


def is_always_on(entry: Entry) -> bool:
    """Tell whether an entry belongs to an always-on activity."""
    return activity_of(entry)["always_on"]


# CORE - SELECTION ---------------------------------------------------------------- #


def entries_for_role(entries: Sequence[Entry], role: str) -> List[Entry]:
    """Give the entries for an agent role, in load order: an entry with no roles goes to every role."""
    return [entry for entry in entries if not entry.agent_roles or role in entry.agent_roles]


def by_activity(entries: Sequence[Entry]) -> Dict[str, List[Entry]]:
    """Group entries by the name of their activity, the activities in name order and each group in load order."""
    groups: Dict[str, List[Entry]] = {}
    for entry in entries:
        groups.setdefault(activity_of(entry)["name"], []).append(entry)
    return dict(sorted(groups.items()))


def in_name_order(entries: Sequence[Entry]) -> List[Entry]:
    """Give entries in the order they are rendered: by name."""
    return sorted(entries, key=lambda entry: entry.name)


# CORE - ACTIVITY FIELDS ---------------------------------------------------------------- #


def defining_entry(group: Sequence[Entry]) -> Entry:
    """Give the entry whose activity fields an activity takes: the last one in load order with a `load_when`, else the last one, so a later module's document wins."""
    with_load_when = [entry for entry in group if activity_of(entry)["load_when"]]
    return (with_load_when or list(group))[-1]


def load_when(group: Sequence[Entry]) -> str:
    """Give the text by which the agent decides to load an activity."""
    return activity_of(defining_entry(group))["load_when"]


def filetypes(group: Sequence[Entry]) -> List[str]:
    """Give the file patterns of an activity: those of the last entry in load order that has any."""
    for entry in reversed(list(group)):
        patterns = activity_of(entry)["filetypes"]
        if patterns:
            return list(patterns)
    return []


def bringing_module(group: Sequence[Entry]) -> str:
    """Give the entry name of the module that brings an activity, whose place in the load order and measured loads it takes."""
    return defining_entry(group).module
