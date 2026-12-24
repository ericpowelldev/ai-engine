"""Reader of the frontmatter of a markdown document: lines of `key: value` between two `---` lines, with a group nested by two spaces of indent, and a list of `- item` lines under a key with no value. A line that starts with `#` after its indent is a comment."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Any, List, Optional, Sequence, Tuple

from lib.documents.value_text import BOOLEAN_TEXTS

# TYPES ---------------------------------------------------------------- #

Line = Tuple[int, str]

# CONSTANTS ---------------------------------------------------------------- #

COMMENT_MARK = "#"
FENCE = "---"
INDENT_WIDTH = 2
LIST_ITEM_MARK = "-"

# HELPERS ---------------------------------------------------------------- #


def _indent_of(raw: str) -> int:
    """Count the leading spaces of a line."""
    return len(raw) - len(raw.lstrip(" "))


def _value_of(text: str) -> Tuple[Any, Optional[str]]:
    """Read one value: a quoted text, a list in brackets in JSON's form, an unquoted `true` or `false` as a boolean, or a plain text."""
    if text.startswith('"'):
        try:
            value = json.loads(text)
        except ValueError:
            return None, "a quoted text is not closed or holds a bad escape"
        return (value, None) if isinstance(value, str) else (None, "a quoted text is not valid")
    if len(text) >= 2 and text.startswith("'") and text.endswith("'"):
        return text[1:-1], None
    if text.startswith("["):
        try:
            value = json.loads(text)
        except ValueError:
            return None, "a list must be in brackets in JSON's form"
        return (value, None) if isinstance(value, list) else (None, "a list must be in brackets in JSON's form")
    return BOOLEAN_TEXTS.get(text, text), None


def _is_list_item(raw: str) -> bool:
    """Tell whether a line is a list item: a `-` alone, or a `-` and a space before its value."""
    stripped = raw.strip()
    return stripped == LIST_ITEM_MARK or stripped.startswith(LIST_ITEM_MARK + " ")


def _list_indent(lines: List[Line], position: int, key_indent: int) -> Optional[int]:
    """Give the indent of the list that opens at a position under a key with no value, or None when no list opens there. A list sits at the key's own indent or one level deeper."""
    if position >= len(lines) or not _is_list_item(lines[position][1]):
        return None
    indent = _indent_of(lines[position][1])
    return indent if indent in (key_indent, key_indent + INDENT_WIDTH) else None


def _read_list(lines: List[Line], position: int, indent: int) -> Tuple[list, int, Optional[str]]:
    """Read the `- item` lines at one indent, giving the items, the position after them, and a problem when a line is wrong."""
    items: list = []
    while position < len(lines):
        number, raw = lines[position]
        if _indent_of(raw) != indent or not _is_list_item(raw):
            if _indent_of(raw) > indent:
                return items, position, f"line {number}: a list item holds one value on its own line"
            break
        text = raw.strip()[len(LIST_ITEM_MARK) :].strip()
        if not text:
            return items, position, f"line {number}: a list item has no value"
        value, problem = _value_of(text)
        if problem:
            return items, position, f"line {number}: {problem}"
        items.append(value)
        position += 1
    return items, position, None


def _read_group(lines: List[Line], position: int, depth: int) -> Tuple[dict, int, Optional[str]]:
    """Read the keys at one depth of indent, giving the group, the position after it, and a problem when a line is wrong."""
    group: dict = {}
    width = depth * INDENT_WIDTH
    while position < len(lines):
        number, raw = lines[position]
        indent = _indent_of(raw)
        if raw[indent:].startswith("\t"):
            return group, position, f"line {number}: use spaces to indent"
        if indent < width:
            break
        if indent != width:
            return group, position, f"line {number}: the indent must be {INDENT_WIDTH} spaces deeper than the line above"
        if _is_list_item(raw):
            return group, position, f"line {number}: a list item must follow a key with no value"
        key, separator, rest = raw.strip().partition(":")
        key = key.strip()
        if not separator or not key:
            return group, position, f"line {number}: a line must be a key, a colon, and a value"
        if key in group:
            return group, position, f"line {number}: the key {key} is repeated"
        position += 1
        rest = rest.strip()
        if rest:
            value, problem = _value_of(rest)
            if problem:
                return group, position, f"line {number}: {problem}"
        elif _list_indent(lines, position, indent) is not None:
            value, position, problem = _read_list(lines, position, _list_indent(lines, position, indent))
            if problem:
                return group, position, problem
        elif position < len(lines) and _indent_of(lines[position][1]) > indent:
            value, position, problem = _read_group(lines, position, depth + 1)
            if problem:
                return group, position, problem
        else:
            value = ""
        group[key] = value
    return group, position, None


def _parse(raw_lines: List[Line]) -> Tuple[Optional[dict], Optional[str]]:
    """Parse the frontmatter lines without the blank and comment lines, giving the group or a problem."""
    lines = [(number, raw) for number, raw in raw_lines if raw.strip() and not raw.lstrip().startswith(COMMENT_MARK)]
    group, position, problem = _read_group(lines, 0, 0)
    if problem:
        return None, problem
    if position < len(lines):
        return None, f"line {lines[position][0]}: the indent does not fit a key above"
    return group, None


# CORE - FRONTMATTER SPLITTING ---------------------------------------------------------------- #


def frontmatter_line_count(lines: Sequence[str]) -> int:
    """Give the line count of a leading frontmatter block with its fences, or 0 when there is none or it is never closed."""
    if not lines or lines[0].strip() != FENCE:
        return 0
    for index in range(1, len(lines)):
        if lines[index].strip() == FENCE:
            return index + 1
    return 0


def split_document(text: str) -> Tuple[Optional[dict], str, Optional[str]]:
    """Split a document's text into its frontmatter group and its body, giving no group when no frontmatter opens it, and a problem when it is wrong."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != FENCE:
        return None, text, None
    for index in range(1, len(lines)):
        if lines[index].strip() == FENCE:
            group, problem = _parse([(number + 1, raw) for number, raw in enumerate(lines[1:index], start=1)])
            return group, "\n".join(lines[index + 1 :]).strip(), problem
    return None, text, "the frontmatter is not closed"
