"""usage_state.py: what the collector keeps between runs: the read state of each transcript, the lock folder, and the failure file.

The ledger's folder holds a folder per session, whose `reads/` holds one state file per transcript, `lock/` (only while a run is writing, with an `owner` file that holds the process id of the run), and the failure file (only after a failed run).
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import itertools
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional

from lib.files import lock_folder
from lib.files.files import once_closed, write_whole
from lib.sessions.folders import find_session_folder, session_folders
from lib.transcripts.model import Cursor

from .usage_ledger import FIGURE_KEYS

# TYPES ---------------------------------------------------------------- #


@dataclass
class TranscriptState:
    """What a run keeps of one transcript: the session it belongs to, whether it is a worker's, the cursor, the open prompt's figures, and the worker launches."""

    transcript: str
    cursor: Cursor
    session: str = ""
    worker: bool = False
    # The figures of the current prompt that no line holds yet, with its number under `prompt`.
    open: Optional[dict] = None
    open_time: str = ""
    # A worker launch's tool use id to its prompt. The newest `LAUNCHES_KEPT` are kept.
    launches: Dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class StoredState:
    """One state file as a run read it: its place, its content, and when it was last written."""

    path: Path
    data: dict
    modified: int


@dataclass(frozen=True)
class CollectorFailure:
    """What the failure file says of the run that failed: its time in UTC and its error, each an empty text when the file does not tell it."""

    time: str = ""
    error: str = ""


# The state files of every session by the transcript that each names.
StoredStates = Dict[str, List[StoredState]]


# CONSTANTS ---------------------------------------------------------------- #

READS_FOLDER = "reads"
LOCK_FOLDER = "lock"
FAILURE_FILE = "collector-failure.txt"
STATE_SUFFIX = ".json"
PROMPT_KEY = "prompt"
LAUNCHES_KEPT = 500
# The age after which a lock whose owner cannot be told is broken.
STALE_LOCK_SECONDS = 300
FAILURE_TIME_KEY = "time"
FAILURE_ERROR_KEY = "error"
FAILURE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# HELPERS - STATE ---------------------------------------------------------------- #


def free_state_file(reads: Path, transcript: Path) -> Path:
    """Give the first free state file of a transcript in a session's reads: named after the transcript's file, with a number from 2 when that is taken."""
    names = itertools.chain([transcript.stem], (f"{transcript.stem}-{number}" for number in itertools.count(2)))
    return next(path for path in (reads / f"{name}{STATE_SUFFIX}" for name in names) if not path.exists())


def state_from(transcript: Path, data: object) -> TranscriptState:
    """Build a state from its stored form. Raises when a field is missing or of the wrong type."""
    if not isinstance(data, dict):
        raise TypeError("a dict is needed")
    session, worker, opened, open_time, launches = data["session"], data["worker"], data["open"], data["open_time"], data["launches"]
    if not isinstance(session, str) or not isinstance(worker, bool):
        raise TypeError("session or worker is malformed")
    if opened is not None and not (isinstance(opened, dict) and isinstance(opened.get(PROMPT_KEY), int) and all(key in opened for key in FIGURE_KEYS)):
        raise TypeError("open is malformed")
    if not isinstance(open_time, str):
        raise TypeError("open_time is malformed")
    if not isinstance(launches, dict) or not all(isinstance(key, str) and isinstance(value, int) for key, value in launches.items()):
        raise TypeError("launches is malformed")
    return TranscriptState(transcript.as_posix(), Cursor.from_dict(data["cursor"]), session, worker, opened, open_time, dict(launches))


def stored_data(path: Path) -> Optional[dict]:
    """Give the stored form of a state file, or None when it is unreadable or no object."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def transcript_of(data: Optional[dict]) -> Optional[Path]:
    """Give the transcript that a state's stored form names, or None when it names none."""
    transcript = (data or {}).get("transcript")
    return Path(transcript) if isinstance(transcript, str) and transcript else None


def state_files(session_folder: Path) -> Iterator[Path]:
    """Give the state files of one session."""
    return (session_folder / READS_FOLDER).glob(f"*{STATE_SUFFIX}")


def modified_time(path: Path) -> int:
    """Give when a file was last written, or 0 when that cannot be told."""
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def remove_file(path: Path) -> None:
    """Delete a file, leaving one that cannot be deleted."""
    try:
        once_closed(path.unlink)
    except OSError:
        pass


# CORE - STATE ---------------------------------------------------------------- #


def sweep_states(folder: Path) -> StoredStates:
    """Read every session's state files once, delete the ones whose transcript is gone and the ones that name none, and give the others by their transcript."""
    stored: StoredStates = {}
    for session_folder in session_folders(folder):
        for path in state_files(session_folder):
            data = stored_data(path)
            transcript = transcript_of(data)
            if transcript is None or not transcript.exists():
                remove_file(path)
                continue
            stored.setdefault(transcript.as_posix(), []).append(StoredState(path, data, modified_time(path)))
    return stored


def read_state(stored: StoredStates, transcript: Path) -> TranscriptState:
    """Give the newest stored state of a transcript, from any session, or a fresh one when there is none or it is malformed."""
    newest = max(stored.get(transcript.as_posix(), []), key=lambda state: state.modified, default=None)
    try:
        return state_from(transcript, newest.data if newest else None)
    except (ValueError, KeyError, TypeError):
        return TranscriptState(transcript.as_posix(), Cursor())


def write_state(session_folder: Path, state: TranscriptState, stored: StoredStates) -> None:
    """Write the read state of a transcript in a session's folder, then delete every other state that names the transcript, so that a state of another session's folder moves here."""
    data = {
        "transcript": state.transcript,
        "session": state.session,
        "worker": state.worker,
        "cursor": state.cursor.to_dict(),
        "open": state.open,
        "open_time": state.open_time,
        "launches": state.launches,
    }
    reads = session_folder / READS_FOLDER
    found = [one.path for one in stored.get(state.transcript, [])]
    target = next((path for path in found if path.parent == reads), None) or free_state_file(reads, Path(state.transcript))
    write_whole(target, json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    for path in found:
        if path != target:
            remove_file(path)


def session_transcript(folder: Path, session: str) -> Optional[Path]:
    """Give the main transcript of a session that the collector has read, the one read last of several, or None when it has read none."""
    session_folder = find_session_folder(folder, session)
    if session_folder is None:
        return None
    for path in sorted(state_files(session_folder), key=modified_time, reverse=True):
        data = stored_data(path)
        transcript = transcript_of(data)
        if transcript is not None and data.get("worker") is False:
            return transcript
    return None


# CORE - LOCK ---------------------------------------------------------------- #


def acquire_lock(folder: Path, wait_seconds: float, clock: Callable[[], float] = time.time, sleep: Callable[[float], None] = time.sleep) -> bool:
    """Take the ledger's lock folder, waiting up to `wait_seconds`. A lock whose owner process is gone, or that is older than `STALE_LOCK_SECONDS`, is broken."""
    folder.mkdir(parents=True, exist_ok=True)
    return lock_folder.acquire_lock(folder / LOCK_FOLDER, wait_seconds, STALE_LOCK_SECONDS, clock, sleep)


def release_lock(folder: Path) -> None:
    """Remove the ledger's lock folder."""
    lock_folder.release_lock(folder / LOCK_FOLDER)


# CORE - FAILURE FILE ---------------------------------------------------------------- #


def record_failure(folder: Path, error: BaseException, now: datetime) -> None:
    """Write the failure file: the time in UTC and the error of the run that failed, replacing an earlier one."""
    text = f"{FAILURE_TIME_KEY}={now.strftime(FAILURE_TIME_FORMAT)}\n{FAILURE_ERROR_KEY}={type(error).__name__}: {error}\n"
    try:
        write_whole(folder / FAILURE_FILE, text)
    except OSError:
        pass


def is_failure_time(text: str) -> bool:
    """Tell whether a text is a time as the failure file states it."""
    try:
        datetime.strptime(text, FAILURE_TIME_FORMAT)
    except ValueError:
        return False
    return True


def failure_from(text: str) -> CollectorFailure:
    """Build a failure from the failure file's text: the first line of each key, since the error's message can have lines of its own."""
    stated: Dict[str, str] = {}
    for line in text.splitlines():
        key, _, value = line.partition("=")
        stated.setdefault(key, value.strip())
    time_text = stated.get(FAILURE_TIME_KEY, "")
    return CollectorFailure(time_text if is_failure_time(time_text) else "", stated.get(FAILURE_ERROR_KEY, ""))


def read_failure(folder: Path) -> Optional[CollectorFailure]:
    """Give the failure that the failure file records, or None when there is no such file. One that cannot be read is still a failure, of which nothing is known."""
    path = folder / FAILURE_FILE
    try:
        return failure_from(once_closed(lambda: path.read_text(encoding="utf-8", errors="replace")))
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return CollectorFailure()


def clear_failure(folder: Path) -> None:
    """Remove the failure file after a run that succeeded."""
    remove_file(folder / FAILURE_FILE)
