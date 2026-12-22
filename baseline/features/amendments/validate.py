"""The content-type `amendments` and its validator: one markdown file with a section for each part of a text that it changes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from baseline.features.modules.declaration import FEATURE_KEY
from lib.documents.documents import read_document
from lib.documents.item import MARKDOWN_SUFFIX, part_name
from lib.documents.routing import count_limit

# CONSTANTS ---------------------------------------------------------------- #

AMENDMENTS_TYPE = "amendments"
# The last folders of the place of a module's amendments.
PLACE = ("content", AMENDMENTS_TYPE)

ACTION_ADDS = "adds"
ACTION_REMOVES = "removes"
ACTION_REPLACES = "replaces"
ACTIONS = (ACTION_ADDS, ACTION_REMOVES, ACTION_REPLACES)
PART_LIMIT = "part_chars"
SECTION_PREFIX = "## "
TITLE_PREFIX = "# "

# HELPERS ---------------------------------------------------------------- #


def _target_of(path: Path) -> str:
    """Give the name of the text that a file amends: the file's name without `.md`, after the name of its folder when it sits in one."""
    return path.stem if path.absolute().parent.parts[-len(PLACE) :] == PLACE else part_name(path.parent.name, path.stem)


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
    lines: List[str] = []
    for line in text.splitlines():
        if line.startswith(SECTION_PREFIX):
            heading = _heading_of(line)
            lines = []
            if heading is None:
                problems.append(f"the heading '{line.strip()}' must read '{SECTION_PREFIX}<part> ({'|'.join(ACTIONS)})'")
            else:
                sections.append({"part": heading[0], "action": heading[1], "text": lines})
        elif sections or problems:
            lines.append(line)
        elif line.strip() and not line.startswith(TITLE_PREFIX):
            problems.append("text before the first section must be a title")
    return [{**section, "text": "\n".join(section["text"]).strip()} for section in sections], problems


def _section_problem(section: dict) -> Optional[str]:
    """Say what is wrong with the text of a section, or give None."""
    if section["action"] == ACTION_REMOVES:
        return "must have no text" if section["text"] else None
    return None if section["text"] else "has no text"


def _file_problems(frontmatter: dict, sections: List[dict]) -> List[str]:
    """List what is wrong with a file's frontmatter and with its sections."""
    problems = [f"{key} is no field of an amendment, which states only {FEATURE_KEY}" for key in frontmatter if key != FEATURE_KEY]
    if not sections:
        problems.append("the file has no section")
    found = ((section, _section_problem(section)) for section in sections)
    return problems + [f"the part {section['part']} ({section['action']}) {problem}" for section, problem in found if problem]


# CORE - AMENDMENT VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Give the entry of an amendment file, named by its absolute path, and the problems found. A section over the limit `part_chars` is left out, and a file with any other problem gives no entry."""
    path = Path(path)
    if path.suffix != MARKDOWN_SUFFIX or path.is_dir():
        return [], ["only a markdown file is an amendment"]
    frontmatter, body, problem = read_document(path)
    if problem:
        return [], [problem]
    sections, problems = _split_sections(body)
    problems += _file_problems(frontmatter or {}, sections)
    if problems:
        return [], problems
    limit = count_limit(limits, PART_LIMIT)
    over = [section for section in sections if limit is not None and len(section["text"]) > limit]
    problems = [f"the part {section['part']} is over the limit of {PART_LIMIT}, so it is not applied" for section in over]
    kept = [section for section in sections if section not in over]
    return [{"name": str(path.resolve()), "fields": {"target": _target_of(path), "parts": kept}}] if kept else [], problems
