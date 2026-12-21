"""usage_state.py: what the collector keeps between runs: the read state of each transcript, the lock folder, and the failure file.

The ledger's folder holds `offsets/` (one state file per transcript), `lock/` (only while a run is writing, with an `owner` file that holds the process id of the run), and the failure file (only after a failed run).
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Optional

from lib.files import lock_folder
from lib.files.files import write_whole
from lib.files.python_file import load_python_file
from lib.transcripts.model import Cursor

usage_ledger = load_python_file(Path(__file__).resolve().parent / "usage_ledger.py", once=True)
FIGURE_KEYS = usage_ledger.FIGURE_KEYS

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


# CONSTANTS ---------------------------------------------------------------- #

OFFSETS_FOLDER = "offsets"
LOCK_FOLDER = "lock"
FAILURE_FILE = "collector-failure.txt"
STATE_SUFFIX = ".json"
STATE_KEY_LENGTH = 16
PROMPT_KEY = "prompt"
LAUNCHES_KEPT = 500
# The age after which a lock whose owner cannot be told is broken.
STALE_LOCK_SECONDS = 300
FAILURE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# HELPERS - STATE ---------------------------------------------------------------- #


def state_file(folder: Path, transcript: Path) -> Path:
    """Give the file that holds the read state of one transcript."""
    key = hashlib.sha1(transcript.as_posix().encode("utf-8")).hexdigest()[:STATE_KEY_LENGTH]
    return folder / OFFSETS_FOLDER / f"{key}{STATE_SUFFIX}"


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


def stored_transcript(path: Path) -> Optional[Path]:
    """Give the transcript that a state file names, or None when the file is unreadable or malformed."""
    transcript = (stored_data(path) or {}).get("transcript")
    return Path(transcript) if isinstance(transcript, str) and transcript else None


# CORE - STATE ---------------------------------------------------------------- #


def read_state(folder: Path, transcript: Path) -> TranscriptState:
    """Give the stored state of a transcript, or a fresh one for a missing or malformed file."""
    try:
        return state_from(transcript, json.loads(state_file(folder, transcript).read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError):
        return TranscriptState(transcript.as_posix(), Cursor())


def write_state(folder: Path, state: TranscriptState) -> None:
    """Write the read state of a transcript."""
    data = {
        "transcript": state.transcript,
        "session": state.session,
        "worker": state.worker,
        "cursor": state.cursor.to_dict(),
        "open": state.open,
        "open_time": state.open_time,
        "launches": state.launches,
    }
    write_whole(state_file(folder, Path(state.transcript)), json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def delete_orphan_states(folder: Path) -> None:
    """Delete the state files whose transcript is gone, and the ones that name none."""
    for path in (folder / OFFSETS_FOLDER).glob(f"*{STATE_SUFFIX}"):
        transcript = stored_transcript(path)
        if transcript is not None and transcript.exists():
            continue
        try:
            path.unlink()
        except OSError:
            continue


def session_transcript(folder: Path, session: str) -> Optional[Path]:
    """Give the main transcript of a session that the collector has read, or None when it has read none."""
    for path in sorted((Path(folder) / OFFSETS_FOLDER).glob(f"*{STATE_SUFFIX}")):
        data = stored_data(path) or {}
        if data.get("session") == session and data.get("worker") is False and isinstance(data.get("transcript"), str):
            return Path(data["transcript"])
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
    """Write the failure file: the time and the error of the run that failed, replacing an earlier one."""
    text = f"time={now.strftime(FAILURE_TIME_FORMAT)}\nerror={type(error).__name__}: {error}\n"
    try:
        write_whole(folder / FAILURE_FILE, text)
    except OSError:
        pass


def clear_failure(folder: Path) -> None:
    """Remove the failure file after a run that succeeded."""
    try:
        (folder / FAILURE_FILE).unlink()
    except OSError:
        pass
