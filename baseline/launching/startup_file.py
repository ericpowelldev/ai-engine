"""A marked block in a shell startup file: appended, and removed again with the rest of the file kept byte for byte."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from lib.files.files import write_whole

# CONSTANTS ---------------------------------------------------------------- #

TEXT_ENCODING = "utf-8"
TEXT_ERRORS = "surrogateescape"
ESCAPED_CHARACTERS = "\\\"$`"

# The outcomes of a removal
REMOVED = "removed"
GONE = "gone"
EDITED = "edited"

# HELPERS ---------------------------------------------------------------- #


def read_exact(file: Path) -> Optional[str]:
    """Read a file as text with its line endings and stray bytes kept, or None when it is missing."""
    if not Path(file).is_file():
        return None
    return Path(file).read_bytes().decode(TEXT_ENCODING, TEXT_ERRORS)


def write_exact(file: Path, text: str) -> None:
    """Write a file whole. A link is written through to its target, the mode of an existing file is kept, and stray bytes go back as they were read."""
    write_whole(Path(file), text, follow_link=True, keep_mode=True, keep_stray_bytes=True)


def _held_text(text: str, block: str) -> str:
    """Give the exact text that a file holds for a block: the blank line before it when there is one, and the line ending after it."""
    index = text.index(block)
    separator = "\n" if text[:index].endswith("\n\n") else ""
    ending = "\n" if text[index + len(block):].startswith("\n") else ""
    return separator + block + ending


# CORE - STARTUP FILE BLOCKS ---------------------------------------------------------------- #


def escape_double_quoted(value: str) -> str:
    """Escape the characters that a double-quoted shell word reads specially."""
    for character in ESCAPED_CHARACTERS:
        value = value.replace(character, "\\" + character)
    return value


def export_line(name: str, value: str, keep_before: str = "") -> str:
    """Build an export line. The text `keep_before` goes in as written, ahead of the escaped value."""
    return 'export %s="%s%s"' % (name, keep_before, escape_double_quoted(value))


def names_folder(file: Path, folder: str) -> bool:
    """Tell whether a line of the file names the folder."""
    text = read_exact(file)
    return text is not None and any(folder in line for line in text.splitlines())


def holds_block(file: Path, block: str) -> bool:
    """Tell whether the file holds the block."""
    text = read_exact(file)
    return text is not None and block in text


def by_hand_note(file: str, appended: str) -> str:
    """Build the line that names the file and the lines to remove by hand when the appended text is no longer found."""
    lines = " / ".join(appended.strip("\n").splitlines())
    return f"{file} was edited and no longer holds the lines that the engine added, so they are left in it: remove these lines by hand: {lines}"


def append_block(file: Path, block: str) -> str:
    """Append the block after a blank line (none in an empty or missing file), unless the file holds it. Return the exact text that a removal takes out again: the appended text, or the text the file already holds for the block."""
    text = read_exact(file) or ""
    if block in text:
        return _held_text(text, block)
    if not text:
        separator = ""
    else:
        separator = "\n" if text.endswith("\n") else "\n\n"
    appended = separator + block + "\n"
    write_exact(file, text + appended)
    return appended


def remaining_after_removal(file: Path, appended: str) -> Optional[str]:
    """Give the text the file would hold once the appended text is removed, or None when the file or the text is not there."""
    text = read_exact(file)
    if text is None or appended not in text:
        return None
    return text.replace(appended, "", 1)


def remove_block(file: Path, appended: str, created: bool) -> str:
    """Remove exactly the appended text. A file left empty is deleted only when the append created it and it is no link; otherwise it is emptied in place, through a link. Return `REMOVED`, `GONE` for a missing file, or `EDITED` when the text is not found."""
    file = Path(file)
    if not file.exists():
        return GONE
    remaining = remaining_after_removal(file, appended)
    if remaining is None:
        return EDITED
    if remaining or file.is_symlink() or not created:
        write_exact(file, remaining)
    else:
        file.unlink()
    return REMOVED
