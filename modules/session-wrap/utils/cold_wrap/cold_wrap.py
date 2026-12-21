"""The cold wrap's watcher, which wakes an idle session that wrote a file since its last wrap, so that it captures what a compaction would lose.

A brand's watcher file calls `watch_session` on each prompt of a session, with the session's identifier, the path of its transcript, and the wired folder. Each call becomes the session's newest watcher, so a new prompt ends the wait of the watcher before it.
The watcher reads the settings file of `cold_wrap_settings.py`, keeps its state in the folder `cold-wrap/` of the session's folder in the state folder, and reads the session's transcript in increments from a saved place, through the transcript reader that the settings name.
It wakes the session once the session has been idle for the idle time (no entry for that long, and no tool call waiting for its result) and wrote a file in a prompt after the prompt of its last wrap. Work that it has already named is never named again. It ends quietly at the give-up time.
A prompt counts as a wrap when it uses a procedure named in `WRAP_PROCEDURES`, and the writes of that same prompt belong to the wrap.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from lib.files.files import write_whole
from lib.files.python_file import load_python_file
from lib.sessions import watching
from lib.sessions.values import session_folder
from lib.sessions.watching import Clock
from lib.transcripts.model import Cursor
from lib.transcripts.readers import load_reader

cold_wrap_settings = load_python_file(Path(__file__).resolve().parent / "cold_wrap_settings.py", once=True)
GIVE_UP_SECONDS = cold_wrap_settings.GIVE_UP_SECONDS
IDLE_SECONDS = cold_wrap_settings.IDLE_SECONDS
STATE_FOLDER = cold_wrap_settings.STATE_FOLDER
TRANSCRIPT_READER = cold_wrap_settings.TRANSCRIPT_READER

# TYPES ---------------------------------------------------------------- #


@dataclass
class Progress:
    """What the watcher knows of the session: where its read stopped, the time of the latest entry, and the prompts of the latest write, the latest wrap, and the work already named."""

    cursor: Cursor = field(default_factory=Cursor)
    last_entry: float = 0.0
    write_prompt: int = -1
    wrap_prompt: int = -1
    named_prompt: int = -1

    def is_unwrapped(self) -> bool:
        """Tell whether the session wrote a file in a prompt after the latest wrap and after the work already named."""
        return self.write_prompt > max(self.wrap_prompt, self.named_prompt)


# CONSTANTS ---------------------------------------------------------------- #

STATE_SUBFOLDER = "cold-wrap"
NEWEST_FILE_NAME = "newest"
PROGRESS_FILE_NAME = "progress.json"
COLD_WRAP_PROCEDURE = "cold-wrap"
# The procedures of this module that wrap a session.
WRAP_PROCEDURES = (COLD_WRAP_PROCEDURE, "wrap")
# The longest sleep between two looks.
STEP_SECONDS = 60
LABEL_START = "Cold wrap:"

# HELPERS ---------------------------------------------------------------- #


def is_wrap_name(name: str) -> bool:
    """Tell whether a procedure's name, with any namespace before a colon dropped, is a procedure that wraps a session."""
    return name.rsplit(":", 1)[-1] in WRAP_PROCEDURES


def state_files(state_folder: str, session_id: str) -> Optional[Tuple[Path, Path]]:
    """Give the newest-runner file and the progress file of a session, or None for an identifier that is not safe as a folder name."""
    session = session_folder(Path(state_folder), session_id)
    if session is None:
        return None
    folder = session / STATE_SUBFOLDER
    return folder / NEWEST_FILE_NAME, folder / PROGRESS_FILE_NAME


def number_of(value: object, default: float) -> float:
    """Give a stored number, or the default for anything else."""
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def read_progress(path: Path) -> Progress:
    """Read the saved progress of a session, or a fresh one when it is missing or malformed."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Progress()
    if not isinstance(data, dict):
        return Progress()
    return Progress(
        Cursor.from_dict(data.get("cursor")),
        number_of(data.get("last_entry"), 0.0),
        int(number_of(data.get("write_prompt"), -1)),
        int(number_of(data.get("wrap_prompt"), -1)),
        int(number_of(data.get("named_prompt"), -1)),
    )


def save_progress(path: Path, progress: Progress) -> None:
    """Save the progress of a session in one step."""
    data = {
        "cursor": progress.cursor.to_dict(),
        "last_entry": progress.last_entry,
        "write_prompt": progress.write_prompt,
        "wrap_prompt": progress.wrap_prompt,
        "named_prompt": progress.named_prompt,
    }
    write_whole(path, json.dumps(data))


# CORE - READING ---------------------------------------------------------------- #


def read_more(reader, transcript: Path, progress: Progress) -> None:
    """Read what the transcript gained since the last read, and fold it into the progress. An unreadable transcript changes nothing."""
    try:
        thread, cursor = reader.read_increment(transcript, progress.cursor)
    except OSError:
        return
    progress.cursor = cursor
    progress.last_entry = max(progress.last_entry, thread.last_timestamp)
    for written in thread.written_files:
        progress.write_prompt = max(progress.write_prompt, written.prompt)
    for procedure in thread.procedures:
        if is_wrap_name(procedure.name):
            progress.wrap_prompt = max(progress.wrap_prompt, procedure.prompt)


# CORE - JUDGING ---------------------------------------------------------------- #


def idle_for(progress: Progress, since: float, now: float) -> float:
    """Give how long the session has been idle: since its latest entry or the watcher's start, and never while a tool call waits for its result."""
    if progress.cursor.pending:
        return 0.0
    return now - max(progress.last_entry, since)


def wake_message(idle: float) -> str:
    """Give the message that wakes the session to wrap its work."""
    return (
        f"{LABEL_START} this session has been idle for {watching.minutes(idle)} and wrote files since its last wrap. "
        f"Run the procedure `{COLD_WRAP_PROCEDURE}` now to capture what a compaction would lose and to clean up, "
        "then tell the architect in one or two lines what you captured."
    )


# CORE - WATCHER ---------------------------------------------------------------- #


def watch_until_idle(settings: Dict[str, Any], reader, transcript: Path, files: Tuple[Path, Path], name: str, clock: Clock) -> Optional[str]:
    """Watch the session until it is idle with unwrapped work, and give the wake message, or None when a newer watcher takes over or the give-up time passes."""
    newest, progress_path = files
    idle_seconds = settings[IDLE_SECONDS]
    step = watching.step_seconds(idle_seconds, STEP_SECONDS)
    started = clock.now()
    progress = read_progress(progress_path)
    while watching.is_newest(newest, name) and clock.now() < started + settings[GIVE_UP_SECONDS]:
        read_more(reader, transcript, progress)
        idle = idle_for(progress, started, clock.now())
        if progress.is_unwrapped() and idle >= idle_seconds:
            progress.named_prompt = progress.write_prompt
            save_progress(progress_path, progress)
            return wake_message(idle)
        save_progress(progress_path, progress)
        clock.sleep(step)
    return None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch_session(session_id: str, transcript: str, wired_folder: Path, entry_name: str, clock: Clock) -> Optional[str]:
    """Become the session's newest watcher and watch the session, with the settings of the module's entry in the wired folder. Give the wake message, or None when the settings, the session, the transcript, or the reader cannot be used."""
    settings = cold_wrap_settings.read_cold_wrap_settings(wired_folder, entry_name)
    files = state_files(settings[STATE_FOLDER], session_id) if settings else None
    if settings is None or files is None or not transcript:
        return None
    try:
        reader = load_reader(settings[TRANSCRIPT_READER])
    except ImportError:
        return None
    name = watching.take_over(files[0])
    return watch_until_idle(settings, reader, Path(transcript), files, name, clock)
