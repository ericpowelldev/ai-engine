"""worker_reading.py: what a limit reads of one worker: the worker's model calls from its transcript, through the transcript reader that the settings file names, and the step of the soft token limit noted for it in the session's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.files.python_file import load_python_file
from lib.sessions.values import is_valid_session_id, session_folder
from lib.transcripts.readers import load_reader

limit_settings = load_python_file(Path(__file__).resolve().parent / "limit_settings.py", once=True)
STATE_FOLDER_KEY = limit_settings.STATE_FOLDER_KEY
TRANSCRIPT_READER_KEY = limit_settings.TRANSCRIPT_READER_KEY

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class WorkerCall:
    """One call of a tool as a limit sees it: the session, the worker that makes it with its type, and the session's transcript. A call of the main agent names no worker."""

    session_id: str
    worker_id: str
    worker_type: str
    session_transcript: str


# CONSTANTS ---------------------------------------------------------------- #

WORKER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
# The folder of the limits' own files in a session's folder of the state folder.
STATE_SUBFOLDER = "worker-controls"
MARKER_SUFFIX = ".token-step"

# CORE - TRANSCRIPTS ---------------------------------------------------------------- #


def is_readable_worker_call(call: WorkerCall) -> bool:
    """Tell whether a call names a worker and a session whose identifiers are safe as file names, and a session's transcript."""
    return bool(WORKER_ID_PATTERN.match(call.worker_id)) and is_valid_session_id(call.session_id) and bool(call.session_transcript)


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


def marker_path(settings: Dict[str, Any], call: WorkerCall) -> Optional[Path]:
    """Give the file that keeps the highest step noted for a worker, in the session's folder of the state folder, or None for a session that has none."""
    folder = session_folder(Path(settings[STATE_FOLDER_KEY]), call.session_id)
    return None if folder is None else folder / STATE_SUBFOLDER / f"{call.worker_id}{MARKER_SUFFIX}"


def read_noted_step(path: Path) -> int:
    """Give the highest step noted, or 0 when the file is missing or unreadable."""
    try:
        return max(int(path.read_text(encoding="utf-8").strip()), 0)
    except (OSError, ValueError):
        return 0


def write_noted_step(path: Path, step: int) -> None:
    """Keep the highest step noted."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{step}\n", encoding="utf-8")
