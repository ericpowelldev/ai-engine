"""The lines of a stack: titled sections of plain lines, and the lines of settings in effect with the source of each value."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable, List, Mapping, Optional, Sequence, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class StackSection:
    """One titled section of a stack, whose lines print indented under the title."""

    title: str
    lines: Tuple[str, ...] = ()


# CONSTANTS ---------------------------------------------------------------- #

HIDDEN_TEXT = "(hidden)"
NONE_TEXT = "(none)"
LINE_INDENT = "  "

# The mark of a dotted path that leads to no value, which no value of a setting can equal.
_MISSING = object()

# HELPERS ---------------------------------------------------------------- #

def _value_at(values: Mapping[str, Any], path: str) -> Any:
    """Read the value at a dotted path, or the missing mark when the path leads nowhere."""
    found: Any = values
    for part in path.split("."):
        if not isinstance(found, Mapping) or part not in found:
            return _MISSING
        found = found[part]
    return found


# CORE - STACK LINES ---------------------------------------------------------------- #


def is_hidden_path(path: str, hidden_paths: Iterable[str]) -> bool:
    """Tell whether a dotted path is, or is under, one of the hidden paths."""
    return any(path == hidden or path.startswith(hidden + ".") for hidden in hidden_paths)


def setting_lines(
    values: Mapping[str, Any],
    sources: Mapping[str, str],
    hidden_paths: Iterable[str] = (),
    source_labels: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """List each sourced value as `path = value  [source]`, in path order: a hidden path shows no value, a source prints as its label when it has one, and a path with no value is left out."""
    hidden = tuple(hidden_paths)
    labels = source_labels or {}
    lines = []
    for path in sorted(sources):
        value = _value_at(values, path)
        if value is _MISSING:
            continue
        shown = HIDDEN_TEXT if is_hidden_path(path, hidden) else json.dumps(value, sort_keys=True, ensure_ascii=False)
        lines.append(f"{path} = {shown}  [{labels.get(sources[path], sources[path])}]")
    return lines


def render_stack(sections: Sequence[StackSection]) -> str:
    """Render the sections, each title followed by its indented lines, or by the none mark when it has none, with an empty line between sections."""
    blocks = []
    for section in sections:
        lines = section.lines or (NONE_TEXT,)
        blocks.append("\n".join([section.title, *(f"{LINE_INDENT}{line}" for line in lines)]))
    return "\n\n".join(blocks) + "\n" if blocks else ""
