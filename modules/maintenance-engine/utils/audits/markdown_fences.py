"""The audit `markdown_fences`: each code fence of the engine's Markdown documents that opens after indentation."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
DOCUMENT_SUFFIXES = engine_files.DOCUMENT_SUFFIXES
list_engine_files = engine_files.list_engine_files
relative_name = engine_files.relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "markdown_fences"
FENCE_PATTERN = re.compile(r"^(\s*)(`{3,}|~{3,})")

# HELPERS ---------------------------------------------------------------- #


def closes(fence: Tuple[str, int], line: str) -> bool:
    """Tell whether a line closes the open fence: the same mark, at least as long, and nothing after it."""
    found = FENCE_PATTERN.match(line)
    if not found or found.group(2)[0] != fence[0] or len(found.group(2)) < fence[1]:
        return False
    return line.strip() == found.group(2)


# CORE - MARKDOWN FENCES ---------------------------------------------------------------- #


def indented_fences(lines: List[str]) -> List[int]:
    """Give the numbers of the lines that open a fence after some indentation. The lines inside an open fence are never fences."""
    numbers: List[int] = []
    open_fence: Optional[Tuple[str, int]] = None
    for number, line in enumerate(lines, start=1):
        if open_fence is not None:
            if closes(open_fence, line):
                open_fence = None
            continue
        found = FENCE_PATTERN.match(line)
        if found:
            open_fence = (found.group(2)[0], len(found.group(2)))
            if found.group(1):
                numbers.append(number)
    return numbers


def run(context: EngineContext) -> List[Finding]:
    """Report each fence of the engine's Markdown documents that opens indented."""
    findings: List[Finding] = []
    for path in list_engine_files(context.root, DOCUMENT_SUFFIXES, limits=context.limits):
        for number in indented_fences(read_lines(path)):
            findings.append(Finding(AUDIT_NAME, relative_name(context.root, path), number, "a code fence opens after indentation"))
    return findings
