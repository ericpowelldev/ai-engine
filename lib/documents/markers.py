"""The markers of a text: `when` stretches kept or dropped by options, and `amendable` parts that another text may change. A marker shown inside a code fence is literal text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, List, Mapping, Optional, Set, Tuple

from lib.documents.fences import fenced_spans, is_fenced
from lib.documents.value_text import value_text

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Marker:
    """One marker in a text: its kind (`when`, `amendable`, `/when`, or `/amendable`), its name and value, and the span it covers. A marker alone on its line covers the whole line."""

    kind: str
    name: str
    value: str
    start: int
    end: int


@dataclass(frozen=True)
class AmendablePart:
    """One amendable part: its name, the span from its opening marker to the end of its closing one, and the span of the text between them."""

    name: str
    start: int
    end: int
    text_start: int
    text_end: int


# CONSTANTS ---------------------------------------------------------------- #

AMENDABLE = "amendable"
WHEN = "when"
CLOSING_MARK = "/"

# What stands for an option that the options lack.
NOT_SET = object()

MARKER_PATTERN = re.compile(r"<!--\s*(/?(?:amendable|when)\b[^>]*?)\s*-->")
OPENING_WHEN_PATTERN = re.compile(r"^when:\s*([^=\s]+)\s*=\s*(.*)$")
OPENING_AMENDABLE_PATTERN = re.compile(r"^amendable:\s*(\S.*)$")

# HELPERS ---------------------------------------------------------------- #


def _span(text: str, found: "re.Match[str]") -> Tuple[int, int]:
    """Widen a marker's span to its whole line when only blanks share it."""
    start, end = found.start(), found.end()
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end
    if text[line_start:start].strip() or text[end:line_end].strip():
        return start, end
    return line_start, min(line_end + 1, len(text))


def _marker_of(inner: str, start: int, end: int) -> Tuple[Optional[Marker], str]:
    """Read the inside of a marker comment, giving the marker or the problem with it."""
    if inner in (CLOSING_MARK + WHEN, CLOSING_MARK + AMENDABLE):
        return Marker(inner, "", "", start, end), ""
    opening = OPENING_WHEN_PATTERN.match(inner)
    if opening:
        return Marker(WHEN, opening.group(1), opening.group(2).strip(), start, end), ""
    opening = OPENING_AMENDABLE_PATTERN.match(inner)
    if opening:
        return Marker(AMENDABLE, opening.group(1).strip(), "", start, end), ""
    return None, f"the marker <!-- {inner} --> is malformed"


def _unchecked_markers(text: str) -> Tuple[List[Marker], str]:
    """List the markers of a text outside its code fences in order, with the first problem found while reading them."""
    markers: List[Marker] = []
    fenced = fenced_spans(text)
    for found in MARKER_PATTERN.finditer(text):
        if is_fenced(fenced, found.start()):
            continue
        start, end = _span(text, found)
        marker, problem = _marker_of(found.group(1), start, end)
        if marker is None:
            return [], problem
        markers.append(marker)
    return markers, ""


def _structure_problem(markers: List[Marker]) -> str:
    """Return what is wrong with the order and nesting of the markers, or an empty text. Only an amendable part may sit inside a `when` stretch."""
    open_kinds: List[str] = []
    for marker in markers:
        if marker.kind.startswith(CLOSING_MARK):
            if not open_kinds or CLOSING_MARK + open_kinds[-1] != marker.kind:
                return f"the marker <!-- {marker.kind} --> closes nothing that is open"
            open_kinds.pop()
            continue
        if open_kinds and not (open_kinds[-1] == WHEN and marker.kind == AMENDABLE):
            return f"the marker {marker.kind}: {marker.name} sits inside a {open_kinds[-1]} marker, which only holds an amendable part inside a when stretch"
        open_kinds.append(marker.kind)
    if open_kinds:
        return f"the marker {open_kinds[-1]} is never closed"
    return ""


def _drop_markers(text: str, markers: List[Marker], dropped: Set[int]) -> str:
    """Cut each marker whose position is in `dropped` out of a text."""
    pieces: List[str] = []
    position = 0
    for index, marker in enumerate(markers):
        if index in dropped:
            pieces.append(text[position : marker.start])
            position = marker.end
    pieces.append(text[position:])
    return "".join(pieces)


def _starts_a_line(text: str, position: int) -> bool:
    """Tell whether a position starts a line of a text."""
    return position == 0 or text[position - 1] == "\n"


# CORE - READING ---------------------------------------------------------------- #


def read_markers(text: str) -> Tuple[List[Marker], str]:
    """Read the markers of a text and check their nesting, giving the markers in order or an empty list and the problem."""
    markers, problem = _unchecked_markers(text)
    if problem:
        return [], problem
    problem = _structure_problem(markers)
    return ([], problem) if problem else (markers, "")


def amendable_parts(text: str) -> Tuple[List[AmendablePart], str]:
    """List the amendable parts of a text in order, or none and the problem with its markers."""
    markers, problem = read_markers(text)
    if problem:
        return [], problem
    parts: List[AmendablePart] = []
    opening: Optional[Marker] = None
    for marker in markers:
        if marker.kind == AMENDABLE:
            opening = marker
        elif marker.kind == CLOSING_MARK + AMENDABLE and opening is not None:
            parts.append(AmendablePart(opening.name, opening.start, marker.end, opening.end, marker.start))
            opening = None
    return parts, ""


def map_texts(value: Any, function: Callable[[str], str]) -> Any:
    """Return the value with a function applied to each text at any depth of its lists and objects."""
    if isinstance(value, str):
        return function(value)
    if isinstance(value, dict):
        return {key: map_texts(item, function) for key, item in value.items()}
    if isinstance(value, list):
        return [map_texts(item, function) for item in value]
    return value


# CORE - OPTIONS ---------------------------------------------------------------- #


def _option_at(options: Mapping[str, Any], name: str) -> Any:
    """Give the option of a dotted name, such as `status.style`, or `NOT_SET` when the options lack it."""
    value: Any = options
    for key in name.split("."):
        if not isinstance(value, Mapping) or key not in value:
            return NOT_SET
        value = value[key]
    return value


# CORE - CHANGING ---------------------------------------------------------------- #


def resolve_when(text: str, options: Mapping[str, Any]) -> Tuple[str, List[str]]:
    """Keep each `when` stretch whose option equals its value and drop the others with their markers, giving the text and the problems. A stretch whose option is missing is dropped and reported, and a text with a broken marker stays unchanged."""
    markers, problem = read_markers(text)
    if problem:
        return text, [problem]
    problems: List[str] = []
    pieces: List[str] = []
    position = 0
    dropping = False
    for marker in markers:
        if marker.kind == WHEN:
            value = _option_at(options, marker.name)
            if value is NOT_SET:
                problems.append(f"the marker when: {marker.name} reads an option that is not set")
            dropping = value is NOT_SET or value_text(value) != marker.value
            pieces.append(text[position : marker.start])
            position = marker.end
        elif marker.kind == CLOSING_MARK + WHEN:
            if not dropping:
                pieces.append(text[position : marker.start])
            position = marker.end
            dropping = False
    pieces.append(text[position:])
    return "".join(pieces), problems


def remove_amendable(text: str) -> Tuple[str, List[str]]:
    """Remove each `amendable` marker and keep the text between, giving the text and the problems. A text with a broken marker stays unchanged."""
    markers, problem = read_markers(text)
    if problem:
        return text, [problem]
    dropped = {index for index, marker in enumerate(markers) if marker.kind in (AMENDABLE, CLOSING_MARK + AMENDABLE)}
    return _drop_markers(text, markers, dropped), []


def replace_amendable(text: str, name: str, part_text: str) -> Tuple[str, bool]:
    """Write a new text between the markers of every amendable part with a name, the markers staying, and tell whether the text has such a part. A text with a broken marker stays unchanged."""
    parts, problem = amendable_parts(text)
    named = [part for part in parts if part.name == name]
    if problem or not named:
        return text, False
    result = text
    for part in reversed(named):
        body = part_text
        if body and _starts_a_line(text, part.text_end) and not body.endswith("\n"):
            body += "\n"
        result = result[: part.text_start] + body + result[part.text_end :]
    return result, True
