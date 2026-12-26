"""The text of a file before and after a call of Claude's tools that write, from the tool's input and the file on the disk, with LF line endings."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.names.system_paths import native_path

# CONSTANTS ---------------------------------------------------------------- #

NOTEBOOK_KEY = "notebook_path"
WRITTEN_FILE_KEYS = ("file_path", NOTEBOOK_KEY)

# HELPERS ---------------------------------------------------------------- #


def _with_lf(text: str) -> str:
    """Give a text with LF in place of each CRLF."""
    return text.replace("\r\n", "\n")


def _file_text(file: str) -> Optional[str]:
    """Read the text of a file, empty for one that is not there yet, or give None when it cannot be read or is no UTF-8 text."""
    try:
        return _with_lf(Path(file).read_bytes().decode("utf-8-sig"))
    except FileNotFoundError:
        return ""
    except (OSError, ValueError):
        return None


def _edits_of(tool_input: Dict[str, Any]) -> List[Any]:
    """Give the edits of a call in their order: the list of a tool that takes several, else the call's own input as the one edit."""
    edits = tool_input.get("edits")
    return edits if isinstance(edits, list) else [tool_input]


def _edited_text(text: str, edit: Any) -> Optional[str]:
    """Give a text after one edit, or None for an edit that Claude refuses: an old text that is not there, or that is there more than once without `replace_all`. An empty old text stands for a file that is empty or not there yet."""
    old, new = (edit.get("old_string"), edit.get("new_string")) if isinstance(edit, dict) else (None, None)
    if not isinstance(old, str) or not isinstance(new, str):
        return None
    old, new = _with_lf(old), _with_lf(new)
    if not old:
        return None if text else new
    count = text.count(old)
    if not count or (count > 1 and edit.get("replace_all") is not True):
        return None
    # Claude removes the newline after a deleted text along with it.
    if not new and not old.endswith("\n") and old + "\n" in text:
        old += "\n"
    return text.replace(old, new)


def _has_known_text(tool_input: Dict[str, Any], file: str) -> bool:
    """Tell whether the text of a written file can be known: its path is absolute, and it is no notebook, whose tool writes one cell."""
    return os.path.isabs(file) and not tool_input.get(NOTEBOOK_KEY)


# CORE - WRITTEN TEXT ---------------------------------------------------------------- #


def written_file(tool_input: Dict[str, Any], working_folder: str) -> str:
    """Give the path of the file that a call writes, absolute where the working folder is known, or an empty text."""
    file = next((tool_input[key] for key in WRITTEN_FILE_KEYS if isinstance(tool_input.get(key), str) and tool_input[key]), "")
    path = os.path.expanduser(native_path(file))
    if not file or os.path.isabs(path) or not working_folder:
        return path
    return os.path.normpath(os.path.join(working_folder, path))


def old_text(tool_input: Dict[str, Any], file: str) -> Optional[str]:
    """Give the whole text that the file has now, empty for a new file, or None when it is not known."""
    return _file_text(file) if _has_known_text(tool_input, file) else None


def new_text(tool_input: Dict[str, Any], file: str) -> Optional[str]:
    """Give the whole text that the file will have after the call, or None when it is not known."""
    if not _has_known_text(tool_input, file):
        return None
    if isinstance(tool_input.get("content"), str):
        return _with_lf(tool_input["content"])
    text = _file_text(file)
    for edit in _edits_of(tool_input):
        text = None if text is None else _edited_text(text, edit)
    return text
