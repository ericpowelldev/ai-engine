"""The run of a check that corrects the written file: the file is put back as it was when the check fails or is stopped, so that a script that ends halfway damages nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from lib.files.files import once_closed, write_whole

from .outcomes import OUTCOME_FAILED, Outcome

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class FileState:
    """A file as it was at one moment: the path it was given by, the text of the link there (None for no link), the path of the file itself, its bytes, and its mode."""

    given: Path
    link: Optional[str]
    path: Path
    content: bytes
    mode: int


# CONSTANTS ---------------------------------------------------------------- #

PUT_BACK_NOTE = "The file was put back as it was before the check."

# HELPERS ---------------------------------------------------------------- #


def _link_of(path: Path) -> Optional[str]:
    """Give the text of the link at a path, or None when there is no link."""
    return os.readlink(path) if os.path.islink(path) else None


def _has_content(path: Path, content: bytes) -> bool:
    """Tell whether a file, and no link, is there with these bytes."""
    try:
        return not os.path.islink(path) and path.read_bytes() == content
    except OSError:
        return False


def _has_mode(path: Path, mode: int) -> bool:
    """Tell whether a file is there with this mode."""
    try:
        return stat.S_IMODE(path.stat().st_mode) == mode
    except OSError:
        return False


def _put_back_content(state: FileState) -> bool:
    """Write the bytes of a file back when they are others, whole, or in place where no whole write is possible. Tell whether it was written."""
    if _has_content(state.path, state.content):
        return False
    try:
        write_whole(state.path, state.content.decode("utf-8", "surrogateescape"), keep_stray_bytes=True)
    except OSError:
        if os.path.islink(state.path):
            raise
        # A mode that a script took away would keep the file from being written.
        with contextlib.suppress(OSError):
            os.chmod(state.path, state.mode)
        state.path.write_bytes(state.content)
    return True


def _put_back_mode(state: FileState) -> bool:
    """Give a file its mode again when it has another, telling whether it had one."""
    if _has_mode(state.path, state.mode):
        return False
    os.chmod(state.path, state.mode)
    return True


def _put_back_link(state: FileState) -> bool:
    """Make the link at the given path again, with its own text, when it is not there as it was. Tell whether it was made."""
    if state.link is None or _link_of(state.given) == state.link:
        return False
    once_closed(lambda: state.given.unlink(missing_ok=True))
    os.symlink(state.link, state.given)
    return True


# CORE - CORRECTIONS ---------------------------------------------------------------- #


def read_state(file: str) -> FileState:
    """Read a file as it is now, following a link to its file. Raises OSError when it cannot be read."""
    given = Path(file)
    path = Path(os.path.realpath(file))
    return FileState(given, _link_of(given), path, path.read_bytes(), stat.S_IMODE(path.stat().st_mode))


def put_back(state: FileState) -> bool:
    """Put a file back as it was: its bytes, its mode, and its link. Tell whether anything had changed. Raises OSError when that fails."""
    written = _put_back_content(state)
    mode_set = _put_back_mode(state)
    linked = _put_back_link(state)
    return written or mode_set or linked


def run_correction(check_name: str, file: str, run: Callable[[], Outcome]) -> Outcome:
    """Run a check that corrects a file and give its outcome, with the file put back as it was after a failure. A file that cannot be read is never handed to the check, since it could not be put back."""
    try:
        state = read_state(file)
    except OSError as error:
        return Outcome(OUTCOME_FAILED, f"check {check_name} could not run: its file cannot be read: {error}")
    outcome = run()
    if outcome.kind != OUTCOME_FAILED:
        return outcome
    try:
        changed = put_back(state)
    except OSError as error:
        return Outcome(OUTCOME_FAILED, f"{outcome.message}, and {file} could not be put back as it was: {error}")
    return Outcome(OUTCOME_FAILED, f"{outcome.message}. {PUT_BACK_NOTE}") if changed else outcome
