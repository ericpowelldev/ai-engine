"""File operations: whole writes, reading and rendering a JSON object, the comparison with the disk, and the removal of empty folders."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional, Tuple

# TYPES ---------------------------------------------------------------- #


class NotAnObjectError(ValueError):
    """A JSON file that is valid but holds something other than an object."""


# CONSTANTS ---------------------------------------------------------------- #

TEMPORARY_PREFIX = ".engine-"
TEMPORARY_SUFFIX = ".tmp"

# CORE - FILE OPERATIONS ---------------------------------------------------------------- #


def differs_from_disk(target: Path, text: str) -> bool:
    """Tell whether the disk holds something other than this text at the target: a link counts as different from a real file."""
    if target.is_symlink() or not target.is_file():
        return True
    try:
        return target.read_bytes() != text.encode("utf-8")
    except (OSError, ValueError):
        return True


def object_of(value: object) -> dict:
    """Give a value that is an object, or an empty one for any other value."""
    return value if isinstance(value, dict) else {}


def json_object_of(text: str) -> dict:
    """Give the JSON object that a text holds, or an empty one when it holds anything else."""
    try:
        return object_of(json.loads(text))
    except ValueError:
        return {}


def read_json_object(path: Path) -> dict:
    """Read a JSON file as an object, raising NotAnObjectError for another top-level value, and OSError or ValueError when it cannot be read."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise NotAnObjectError(f"{Path(path).name} does not hold an object")
    return data


def read_json_object_or_problem(path: Path) -> Tuple[Optional[dict], Optional[str]]:
    """Read a JSON file as an object, giving the object, or a problem text when the file is unreadable or holds another value."""
    name = Path(path).name
    try:
        return read_json_object(path), None
    except NotAnObjectError:
        return None, f"{name} does not hold an object"
    except (OSError, ValueError) as error:
        return None, f"cannot read {name}: {error}"


def remove_empty_parents(start: Path, root: Path) -> None:
    """Remove each empty folder from `start` upward, stopping before `root`."""
    current = start
    while current != root and root in current.parents:
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent


def render_json_object(value: dict) -> str:
    """Render an object as JSON with two spaces of indent and a final newline."""
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def write_whole(target: Path, content: str, *, follow_link: bool = False, keep_mode: bool = False, keep_stray_bytes: bool = False) -> None:
    """Write a file whole: to a temporary file beside it, then in place of it. A link at the target is replaced, unless `follow_link` writes through it to its file. `keep_mode` gives the new file the mode of the file it replaces, and `keep_stray_bytes` writes the bytes that a read with surrogate escapes kept back as they were."""
    if follow_link:
        target = Path(os.path.realpath(str(target)))
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=str(target.parent), prefix=TEMPORARY_PREFIX, suffix=TEMPORARY_SUFFIX)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(content.encode("utf-8", "surrogateescape" if keep_stray_bytes else "strict"))
        if keep_mode and target.exists():
            shutil.copymode(str(target), temporary)
        os.replace(temporary, target)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
