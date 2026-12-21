"""Validator of the content-type `amendments`: one markdown file, or a folder of them, gives one entry per file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

# CONSTANTS ---------------------------------------------------------------- #

ACTION_ADDS = "adds"
ACTION_REMOVES = "removes"
ACTION_REPLACES = "replaces"
ACTIONS = (ACTION_ADDS, ACTION_REMOVES, ACTION_REPLACES)
MARKDOWN_SUFFIX = ".md"
PART_LIMIT = "part_chars"
SECTION_PREFIX = "## "
TITLE_PREFIX = "# "

# Joins a folder's name and a file's name into the target of a file inside a folder.
GROUP_SEPARATOR = ":"

# HELPERS ---------------------------------------------------------------- #


def _heading_of(line: str) -> Optional[Tuple[str, str]]:
    """Read a section heading of the form `## <part> (<action>)`, giving the part and the action, or None."""
    if not line.startswith(SECTION_PREFIX) or not line.rstrip().endswith(")"):
        return None
    head, separator, action = line[len(SECTION_PREFIX) :].rstrip()[:-1].rpartition("(")
    part = head.strip()
    if not separator or not part or action.strip() not in ACTIONS:
        return None
    return part, action.strip()


def _split_sections(text: str) -> Tuple[List[dict], List[str]]:
    """Split a document into its sections and the problems of its lines."""
    sections: List[dict] = []
    problems: List[str] = []
    current: Optional[dict] = None
    for line in text.lstrip("\ufeff").splitlines():
        if line.startswith(SECTION_PREFIX):
            heading = _heading_of(line)
            if heading is None:
                problems.append(f"the heading '{line.strip()}' must read '## <part> (adds|removes|replaces)'")
                current = None
                continue
            current = {"part": heading[0], "action": heading[1], "lines": []}
            sections.append(current)
        elif current is not None:
            current["lines"].append(line)
        elif line.strip() and not line.startswith(TITLE_PREFIX):
            problems.append("text before the first section must be a title")
    return sections, problems


def _section_problems(sections: List[dict]) -> List[str]:
    """List what is wrong with the text of each section, keeping each section's text trimmed."""
    problems: List[str] = []
    for section in sections:
        text = "\n".join(section["lines"]).strip()
        label = f"the part {section['part']} ({section['action']})"
        if section["action"] != ACTION_REMOVES and not text:
            problems.append(f"{label} has no text")
        if section["action"] == ACTION_REMOVES and text:
            problems.append(f"{label} must have no text")
        section["text"] = text
    return problems


def _part_limit(limits: Any) -> Optional[int]:
    """Give the most characters the text of one section may have, from the limit `part_chars`, or None when no whole number is set."""
    limit = limits.get(PART_LIMIT) if isinstance(limits, dict) else None
    return limit if isinstance(limit, int) and not isinstance(limit, bool) else None


def _within_limit(path: Path, sections: List[dict], limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Keep the sections whose text is within the limit, with a problem for each one left out."""
    if limit is None:
        return sections, []
    kept = [section for section in sections if len(section["text"]) <= limit]
    problems = [f"{path.name}: the part {section['part']} is over the limit of {PART_LIMIT}, so it is not applied" for section in sections if section not in kept]
    return kept, problems


def _entry_of(path: Path, target: str, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Read one amendment file into its entry, named by its absolute path, with the problems of the file. A section over the limit is left out, and a file left with no section gives no entry."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        return [], [f"{path.name}: cannot read: {error}"]
    sections, problems = _split_sections(text)
    if not sections:
        problems.append("the file has no section")
    problems += _section_problems(sections)
    if problems:
        return [], [f"{path.name}: {problem}" for problem in problems]
    sections, over = _within_limit(path, sections, limit)
    if not sections:
        return [], over
    parts = [{"part": item["part"], "action": item["action"], "text": item["text"]} for item in sections]
    return [{"name": str(path.resolve()), "fields": {"target": target, "parts": parts}}], over


def _folder_entries(folder: Path, limit: Optional[int]) -> Tuple[List[dict], List[str]]:
    """Read each markdown file of a folder, each targeting `<folder>:<file>`, with a problem for any other item."""
    entries: List[dict] = []
    problems: List[str] = []
    for path in sorted(item for item in folder.iterdir() if not item.name.startswith(".")):
        if not path.is_file() or path.suffix != MARKDOWN_SUFFIX:
            problems.append(f"{folder.name}/{path.name}: only markdown files are amendments")
            continue
        found, found_problems = _entry_of(path, f"{folder.name}{GROUP_SEPARATOR}{path.stem}", limit)
        entries += found
        problems += found_problems
    return entries, problems


# CORE - AMENDMENT VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entries of an amendment file or of a folder of them, and a list of problems. A section over the limit `part_chars` is left out."""
    path = Path(path)
    limit = _part_limit(limits)
    if path.is_dir():
        return _folder_entries(path, limit)
    if path.suffix != MARKDOWN_SUFFIX:
        return [], [f"{path.name}: only markdown files are amendments"]
    return _entry_of(path, path.stem, limit)
