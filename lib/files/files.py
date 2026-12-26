"""File operations: whole writes, moves that wait for a file that is open elsewhere, the removal of a folder, a temporary folder, reading and rendering a JSON object, the comparison with the disk, and the removal of empty folders."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Tuple

# TYPES ---------------------------------------------------------------- #


class NotAnObjectError(ValueError):
    """A JSON file that is valid but holds something other than an object."""


# CONSTANTS ---------------------------------------------------------------- #

TEMPORARY_PREFIX = ".engine-"
TEMPORARY_SUFFIX = ".tmp"

# How often, and with what wait between, a file that another process has open is moved, replaced, or removed, which Windows refuses until it is closed.
CLOSED_ATTEMPTS = 40
CLOSED_WAIT_SECONDS = 0.025
# The error of Windows for a folder whose last file is not gone yet, though its removal was asked.
WINDOWS_NOT_EMPTY = 145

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
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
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


def _may_pass(error: OSError) -> bool:
    """Tell whether an error is one that Windows gives while another process has a file open."""
    return isinstance(error, PermissionError) or getattr(error, "winerror", None) == WINDOWS_NOT_EMPTY


def once_closed(action: Callable[[], Any]) -> Any:
    """Do an action that moves, replaces, or removes a file, and give its result, trying again for a moment where Windows refuses because another process has the file open."""
    for _attempt in range(CLOSED_ATTEMPTS - 1 if os.name == "nt" else 0):
        try:
            return action()
        except OSError as error:
            if not _may_pass(error):
                raise
            time.sleep(CLOSED_WAIT_SECONDS)
    return action()


def remove_folder(folder: Path, ignore_errors: bool = False) -> None:
    """Remove a folder with all that is in it, on Windows also a read-only file and one that another process closes within a moment. What cannot be removed raises, or stays when errors are ignored."""
    if os.name != "nt":
        shutil.rmtree(folder, ignore_errors=ignore_errors)
        return

    def remove_read_only(remove: Callable[[str], Any], path: str, _error: Any) -> None:
        """Make a path writable and remove it again, once no other process has it open."""
        try:
            os.chmod(path, stat.S_IWRITE)
            once_closed(lambda: remove(path))
        except OSError:
            if not ignore_errors:
                raise

    shutil.rmtree(folder, onerror=remove_read_only)


@contextmanager
def temporary_folder(prefix: str) -> Iterator[Path]:
    """Give a new temporary folder and remove it after, leaving what a process still has open."""
    folder = Path(tempfile.mkdtemp(prefix=prefix))
    try:
        yield folder
    finally:
        remove_folder(folder, ignore_errors=True)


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
        if os.name == "nt" and target.exists() and not os.access(target, os.W_OK):
            os.chmod(target, stat.S_IWRITE)  # Windows replaces no read-only file
        once_closed(lambda: os.replace(temporary, target))
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
