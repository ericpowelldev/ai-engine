"""worker_reading.py: what a limit reads of one worker: the call that it makes or the launch that starts it, the worker's model calls from its transcript, through the transcript reader that the settings file names, and the step of the soft token limit noted for it in the session's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.sessions.folders import find_session_folder, is_valid_session_id, make_session_folder
from lib.transcripts.readers import load_reader

from .limit_settings import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class WorkerCall:
    """One call of a tool as a limit sees it: the session, the worker that makes it with its type, the session's transcript, and whether the call has run. A call of the main agent names no worker."""

    session_id: str
    worker_id: str
    worker_type: str
    session_transcript: str
    finished: bool = False


@dataclass(frozen=True)
class WorkerLaunch:
    """One launch of a worker as the check of a brief sees it: the worker that makes the launch, empty for the main agent, and the type and the brief of the worker that it starts."""

    launcher_id: str
    worker_type: str
    brief: str


# CONSTANTS ---------------------------------------------------------------- #

# The folder of the limits' own files in a session's folder.
STATE_SUBFOLDER = "workers"
MARKER_SUFFIX = ".token-step"

# CORE - TRANSCRIPTS ---------------------------------------------------------------- #


def is_readable_worker_call(call: WorkerCall) -> bool:
    """Tell whether a call names a worker and a session whose identifiers are safe as file names, and a session's transcript."""
    return is_valid_session_id(call.worker_id) and is_valid_session_id(call.session_id) and bool(call.session_transcript)


def worker_calls(settings: Dict[str, Any], call: WorkerCall) -> Optional[List[Any]]:
    """Give the model calls in the worker's transcript so far, or None when the call cannot be read or the worker has no transcript. A reader that cannot be loaded raises `ImportError`."""
    if not is_readable_worker_call(call):
        return None
    reader = load_reader(settings[TRANSCRIPT_READER_KEY])
    transcript = Path(reader.worker_transcript(Path(call.session_transcript), call.worker_id))
    if not transcript.is_file():
        return None
    return reader.read_thread(transcript).calls


# CORE - NOTED STEPS ---------------------------------------------------------------- #


def marker_in(session_folder: Optional[Path], worker_id: str) -> Optional[Path]:
    """Give the file in a session's folder that keeps the highest step noted for a worker, or None with no folder."""
    return None if session_folder is None else session_folder / STATE_SUBFOLDER / f"{worker_id}{MARKER_SUFFIX}"


def find_marker(settings: Dict[str, Any], call: WorkerCall) -> Optional[Path]:
    """Give the marker to read, or None when the session has no folder. It makes nothing."""
    return marker_in(find_session_folder(Path(settings[SESSIONS_FOLDER_KEY]), call.session_id), call.worker_id)


def make_marker(settings: Dict[str, Any], call: WorkerCall) -> Optional[Path]:
    """Give the marker to write, making the session's folder when there is none. Raises OSError when the folder cannot be had."""
    return marker_in(make_session_folder(Path(settings[SESSIONS_FOLDER_KEY]), call.session_id), call.worker_id)


def read_noted_step(path: Optional[Path]) -> int:
    """Give the highest step noted, or 0 when there is no file or it cannot be read."""
    if path is None:
        return 0
    try:
        return max(int(path.read_text(encoding="utf-8").strip()), 0)
    except (OSError, ValueError):
        return 0


def write_noted_step(path: Path, step: int) -> None:
    """Keep the highest step noted."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{step}\n", encoding="utf-8")
