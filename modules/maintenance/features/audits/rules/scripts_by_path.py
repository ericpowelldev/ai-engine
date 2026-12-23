"""The audit `scripts_by_path`: each command or step of a module's content or documents that starts a script of a module by its path or its file name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Collection, Iterator, List, Optional, Sequence, Tuple

from lib.documents.fences import fenced_line_indexes
from lib.documents.item import SCRIPTS_FOLDER
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

from .findings import Finding, excerpt
from .files import TEST_FILE_PREFIX, TESTS_FOLDER, read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "scripts_by_path"

# A part of a path that stands for a text: `{{...}}`, `<...>`, or `{...}`.
SLOT = r"\{\{[^{}]*\}\}|<[^<>]*>|\{\w+\}"
# The path of a script, whose folders and name can hold slots, and whose folders can be variables. A quote can end before the script's own name.
SCRIPT_PATH = rf"(?P<path>(?:\{{\{{\w+:)?(?:{SLOT}|\$\{{?\w+\}}?|[\w.~*-]|[\"']?/)*?(?:{SLOT}|[\w-])+\.(?:py|sh)(?:\}}\}})?)(?![\w/-]|\.\w)"
# A program that runs the script given to it, with its own options before the script.
RUNNER = r"(?:\bpython[\d.]*|\b(?:ba|da|k|z)?sh|\bpy|\bsource|\bexec|\benv|\buv run|(?<!\S)\.)(?:\s+-[\w=-]+)*"
COMMAND = re.compile(rf"{RUNNER}\s+[\"']?{SCRIPT_PATH}")
# A command that is the script alone, at the start of a line of a fence, after a mark of the shell, or as a code span with something after the script.
LINE_START = re.compile(rf"(?:^|[;&|(]|\$)\s*[\"']?{SCRIPT_PATH}[\"']?(?=\s|$)")
SPAN = re.compile(r"`([^`]+)`")
SPAN_START = re.compile(rf"^[\"']?{SCRIPT_PATH}[\"']?\s+\S")
# The words of a step that has the reader start something.
STEP_WORDS = r"\b(?:call|execute|invoke|launch|run|start)\b[^.;:`{]*"
STEP_BEFORE = re.compile(rf"{STEP_WORDS}$", re.IGNORECASE)
# A step that has the reader start what the code span after it names.
STEP = re.compile(rf"{STEP_WORDS}(?:`(?:\./)?[\"']?|(?=\{{\{{)){SCRIPT_PATH}(?:[\"']?`|(?<=\}}\}}))", re.IGNORECASE)
DENIAL = re.compile(r"\b(?:avoid|instead of|never|not|rather than)\b|n't\b", re.IGNORECASE)

SLOT_PATTERN = re.compile(SLOT)

MESSAGE = "starts the script {name} by its path or file name, and a text names a script by its placeholder, in the line \"{line}\""
DOCUMENT_MESSAGE = "starts the script {name} by its path or file name, and a script of a module starts through the engine's entry script, `engine.py run`, in the line \"{line}\""

# CORE - COMMANDS ---------------------------------------------------------------- #


def started_scripts(line: str, is_fenced: bool, is_document: bool = False) -> Iterator[Tuple[int, str]]:
    """Give the place and the path of each script that a line starts: by a program that runs it, as a command of its own, or as what a step has the reader run. In a document, only a program starts a bare file name, and a code span with more than the script needs a step before it, as a list of scripts with their arguments has none."""
    alone = [(match.start(), match.group("path")) for match in (*(LINE_START.finditer(line) if is_fenced else ()), *STEP.finditer(line))]
    for span in [] if is_fenced else SPAN.finditer(line):
        match = SPAN_START.match(span.group(1))
        if match and (not is_document or STEP_BEFORE.search(line[: span.start()])):
            alone.append((span.start(), match.group("path")))
    yield from ((match.start(), match.group("path")) for match in COMMAND.finditer(line))
    yield from ((place, path) for place, path in alone if not is_document or "/" in path)


def is_denied(line: str, place: int) -> bool:
    """Tell whether the sentence before a place of a line says what is not to be done."""
    return DENIAL.search(re.split(r"[.;:]\s", line[:place])[-1]) is not None


def named_script(path: str, scripts: Collection[str]) -> Optional[str]:
    """Give the file name of a started path when it is a script of a module: one of the file names, or a name with a slot in a `scripts/` folder, a test left out."""
    script = PurePosixPath(path.rstrip("}"))
    name = script.name.rpartition(":")[2]
    if name in scripts:
        return None if name == ENTRY_SCRIPT_FILE_NAME else name
    is_slotted = SLOT_PATTERN.search(name) and SCRIPTS_FOLDER in script.parts[:-1]
    return name if is_slotted and TESTS_FOLDER not in script.parts and not name.startswith(TEST_FILE_PREFIX) else None


def text_findings(path: Path, folder: Path, scripts: Collection[str], is_document: bool) -> Iterator[Finding]:
    """Report each line of one text that starts a script, unless the line denies it."""
    lines = read_lines(path)
    fenced = fenced_line_indexes(lines)
    message = DOCUMENT_MESSAGE if is_document else MESSAGE
    for index, line in enumerate(lines):
        started = [(place, named_script(script, scripts)) for place, script in started_scripts(line, index in fenced, is_document)]
        names = [(place, name) for place, name in started if name and not is_denied(line, place)]
        if names:
            place, name = min(names)
            yield Finding(AUDIT_NAME, relative_name(folder, path), index + 1, message.format(name=name, line=excerpt(line, place)))


def scripts_by_path_findings(files: Sequence[Path], folder: Path, scripts: Collection[str], documents: Sequence[Path] = (), startable: Collection[str] = ()) -> List[Finding]:
    """Report each line that starts a script by a path or its name, the engine's entry script left out, with each path relative to the folder: in the texts of the content, one of `scripts`, and in the documents, one of `startable`, both file names."""
    found = [finding for path in files for finding in text_findings(Path(path), folder, scripts, False)]
    return found + [finding for path in documents for finding in text_findings(Path(path), folder, startable, True)]
