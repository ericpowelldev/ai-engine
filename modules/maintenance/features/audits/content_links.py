"""The placeholders of the texts in a module's `content/`, and the content links among them: each place that names a piece of content, by a `{{SKILL:<name>}}` or an `{{INCLUDE:<file>#<heading>}}`, or a shared document by a `{{FILE:~shared/<document>.md}}` or an include of it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Sequence, Tuple

from baseline.features.placeholders.placeholders import ENV_PATTERN, FILE_PATTERN, INCLUDE_PATTERN, SCRIPT_PATTERN, SKILL_PATTERN
from lib.documents.fences import fenced_line_indexes
from lib.documents.item import SHARED_FOLDER, part_name

from .declared import CONTENT_FOLDER
from .rules.files import list_text_files, read_lines, relative_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Placeholder:
    """One placeholder as a text holds it: its form, its match, the file inside the module, and the line."""

    form: str
    match: "re.Match[str]"
    path: str
    line: int

    @property
    def names(self) -> Tuple[str, ...]:
        """Give the names it answers to: an include, its file and its file with the heading, and any other its one name. A pointer to a shared document answers to that document's name too."""
        name, *heading = filter(None, self.match.groups())
        own = (name, f"{name}#{heading[0]}") if heading else (name,)
        return own + ((self.shared_name,) if self.shared_name else ())

    @property
    def shared_name(self) -> str:
        """Give the name of the shared document that it points to, `~shared--<document>`, or an empty text."""
        target = self.match.group(1) or ""
        if self.form not in (FORM_FILE, FORM_INCLUDE) or not target.startswith(f"{SHARED_FOLDER}/"):
            return ""
        return part_name(SHARED_FOLDER, str(Path(target[len(SHARED_FOLDER) + 1 :]).with_suffix("")))


# CONSTANTS ---------------------------------------------------------------- #

SCANNED_SUFFIXES = (".json", ".md")

FORM_ENV = "env"
FORM_FILE = "file"
FORM_INCLUDE = "include"
FORM_SCRIPT = "script"
FORM_SKILL = "skill"
FORM_PATTERNS = {FORM_ENV: ENV_PATTERN, FORM_FILE: FILE_PATTERN, FORM_INCLUDE: INCLUDE_PATTERN, FORM_SCRIPT: SCRIPT_PATTERN, FORM_SKILL: SKILL_PATTERN}

# The placeholders that name a piece of content.
CONTENT_LINK_FORMS = (FORM_INCLUDE, FORM_SKILL)

# CORE - PLACEHOLDERS ---------------------------------------------------------------- #


def placeholders_of(module: Path) -> Iterator[Placeholder]:
    """Give each placeholder of a module's content in path order, leaving out what a code fence holds."""
    for path in list_text_files(module / CONTENT_FOLDER, SCANNED_SUFFIXES):
        lines = read_lines(path)
        fenced = fenced_line_indexes(lines)
        for index, line in enumerate(lines):
            if index not in fenced:
                for form, pattern in FORM_PATTERNS.items():
                    yield from (Placeholder(form, match, relative_name(module, path), index + 1) for match in pattern.finditer(line))


def find_links(modules: Sequence[Tuple[str, Path]], names: Sequence[str]) -> List[str]:
    """Give one line for each place in the modules that names one of the names, name by name."""
    links = [(key, link) for key, folder in modules for link in placeholders_of(folder) if link.form in CONTENT_LINK_FORMS or link.shared_name]
    return [f"{name}: {key}: {link.path}:{link.line}: {link.form}" for name in names for key, link in links if name in link.names]
