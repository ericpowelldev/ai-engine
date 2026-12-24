"""The shell's startup file: which one it is, and the one block between two marker lines that the engine keeps in it, read and written with every other byte as it was."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import codecs
import os
import re
from pathlib import Path
from typing import List, Mapping, Optional, Tuple

from baseline.features.launching.machine import MAC
from lib.files.files import write_whole

# TYPES ---------------------------------------------------------------- #


class BrokenBlock(ValueError):
    """Marker lines that do not frame exactly one block."""


# CONSTANTS ---------------------------------------------------------------- #

BEGIN_MARKER = "# >>> engine setup >>>"
END_MARKER = "# <<< engine setup <<<"

PATH_LINE_START = "export PATH="

SHELL_VARIABLE = "SHELL"
ZSH_FOLDER_VARIABLE = "ZDOTDIR"
ZSH_FILE_NAME = ".zshrc"
BASH_FILE_NAME = ".bashrc"

# The files that a login shell of bash reads on macOS, the first that exists winning
BASH_LOGIN_FILE_NAMES = (".bash_profile", ".bash_login", ".profile")

# The byte order marks of UTF-16, in whose text a block of single bytes cannot stand
UTF16_MARKS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)

# CORE - STARTUP FILE ---------------------------------------------------------------- #


def shell_startup_file(home: Path, platform: str, environ: Mapping[str, str]) -> Optional[Path]:
    """Give the startup file of the shell that the environment names, or None for a shell that the engine does not know."""
    shell = os.path.basename(environ.get(SHELL_VARIABLE, ""))
    if shell == "zsh":
        return Path(environ.get(ZSH_FOLDER_VARIABLE) or home) / ZSH_FILE_NAME
    if shell != "bash":
        return None
    if platform != MAC:
        return Path(home) / BASH_FILE_NAME
    files = [Path(home) / name for name in BASH_LOGIN_FILE_NAMES]
    return next((file for file in files if file.exists()), files[0])


def read_startup_text(file: Path) -> str:
    """Read a startup file with its line endings and stray bytes kept, or empty text when there is none. Raises OSError when it cannot be read or is UTF-16."""
    try:
        content = Path(file).read_bytes()
    except FileNotFoundError:
        return ""
    if content.startswith(UTF16_MARKS):
        raise OSError(f"{file} is UTF-16 and must be saved as UTF-8")
    return content.decode("utf-8", "surrogateescape")


def write_startup_text(file: Path, text: str, created: bool) -> None:
    """Write a startup file through a link and with its mode, or remove it when the engine created it and nothing is left in it."""
    if created and not text:
        Path(os.path.realpath(str(file))).unlink(missing_ok=True)
        return
    write_whole(Path(file), text, follow_link=True, keep_mode=True, keep_stray_bytes=True)


# CORE - BLOCK ---------------------------------------------------------------- #


def block_span(text: str) -> Optional[Tuple[int, int]]:
    """Give where the block starts and ends in a text, its last line break included, or None when there is none. Raises BrokenBlock."""
    starts: List[int] = []
    ends: List[int] = []
    offset = 0
    for line in text.split("\n"):
        next_offset = offset + len(line) + 1
        if line.rstrip("\r") == BEGIN_MARKER:
            starts.append(offset)
        elif line.rstrip("\r") == END_MARKER:
            ends.append(min(next_offset, len(text)))
        offset = next_offset
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise BrokenBlock(f"the lines {BEGIN_MARKER!r} and {END_MARKER!r} do not frame exactly one block")
    return starts[0], ends[0]


def block_holds_path(text: str) -> bool:
    """Tell whether the block of a text holds a line that sets the path."""
    span = block_span(text)
    return span is not None and any(line.startswith(PATH_LINE_START) for line in text[span[0] : span[1]].split("\n"))


def with_block(text: str, lines: List[str]) -> str:
    """Give the text with the block of these lines: where the block stands, or else at the end. The block's line breaks are always `\\n`, since a shell reads a `\\r` as part of a value."""
    block = "\n".join([BEGIN_MARKER, *lines, END_MARKER])
    span = block_span(text)
    if span is None:
        added = "\n" if text and not text.endswith("\n") else ""
        return text + added + block + "\n"
    start, end = span
    ending = "\n" if text[start:end].endswith("\n") else ""
    return text[:start] + block + ending + text[end:]


def without_block(text: str, added_break: bool) -> str:
    """Give the text without its block, and without the line break added before it when the block is last."""
    span = block_span(text)
    if span is None:
        return text
    before, after = text[: span[0]], text[span[1] :]
    if added_break and not after and before.endswith("\n"):
        before = before[:-1]
    return before + after


def lines_that_set(text: str, variable: str) -> List[int]:
    """Give the numbers of the lines outside the block that set a variable."""
    setting = re.compile(r"\s*(?:(?:export|typeset|declare|readonly)\s+(?:-\S+\s+)*)?%s=" % re.escape(variable))
    span = block_span(text)
    numbers: List[int] = []
    offset = 0
    for number, line in enumerate(text.split("\n"), start=1):
        inside = span is not None and span[0] <= offset < span[1]
        if not inside and setting.match(line):
            numbers.append(number)
        offset += len(line) + 1
    return numbers
