"""The idle wrap's watcher, which wakes an idle session that wrote a file since its last wrap, so that it captures what a compaction would lose.

A brand's watcher file calls `watch_session` on each prompt of a session, with the session's identifier, the path of its transcript, and the wired folder. Each call becomes the session's newest watcher, so a new prompt ends the wait of the watcher before it.
The watcher reads the settings file of `idle_wrap_settings.py`, keeps its state in the folder `idle-wrap/` of the session's folder in the sessions folder, and reads the session's transcript in increments from a saved place, through the transcript reader that the settings name.
It wakes the session once the session has been idle for the idle time (no entry for that long, and no tool call waiting for its result) and wrote a file in a prompt after the prompt of its last wrap. Work that it has already named is never named again. It ends quietly at the give-up time, and when it finds unwrapped work later than `LATE_SECONDS` after the idle time.
A prompt counts as a wrap when it uses a skill named in `WRAP_SKILLS`, and the writes of that same prompt belong to the wrap.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from baseline.features.wired_folder.places import find_module_file
from lib.files.files import write_whole
from lib.options.number_checks import is_number
from lib.options.settings_file import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY
from lib.sessions import watching
from lib.sessions.folders import make_session_folder
from lib.sessions.watchers import GIVE_UP_SECONDS, read_watcher_settings
from lib.sessions.watching import Clock
from lib.transcripts.model import Cursor
from lib.transcripts.readers import load_reader

from . import idle_wrap_settings
from .idle_wrap_settings import IDLE_SECONDS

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

STATE_SUBFOLDER = "idle-wrap"
NEWEST_FILE_NAME = "newest"
PROGRESS_FILE_NAME = "progress.json"
IDLE_WRAP_SKILL = "idle-wrap"
# The skills of this module that wrap a session.
WRAP_SKILLS = (IDLE_WRAP_SKILL, "wrap")
# The longest sleep between two looks.
STEP_SECONDS = 60
# How far past the idle time the session may be idle before the watcher takes the machine to have slept, so that a wake would come after the cache is gone.
LATE_SECONDS = 5 * 60
LABEL_START = "Idle wrap:"

# HELPERS ---------------------------------------------------------------- #


def is_wrap_name(name: str) -> bool:
    """Tell whether a skill's name, with any namespace before a colon dropped, is a skill that wraps a session."""
    return name.rsplit(":", 1)[-1] in WRAP_SKILLS


def state_files(sessions_folder: str, session_id: str) -> Optional[Tuple[Path, Path]]:
    """Give the newest-runner file and the progress file of a session, making the session's folder when there is none, or None for an identifier that is not valid or a folder that cannot be had."""
    try:
        session = make_session_folder(Path(sessions_folder), session_id)
    except OSError:
        return None
    if session is None:
        return None
    folder = session / STATE_SUBFOLDER
    return folder / NEWEST_FILE_NAME, folder / PROGRESS_FILE_NAME


def number_of(value: object, default: float) -> float:
    """Give a stored number, or the default for anything else."""
    return float(value) if is_number(value) else default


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
    for skill in thread.skills:
        if is_wrap_name(skill.name):
            progress.wrap_prompt = max(progress.wrap_prompt, skill.prompt)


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
        f"Run the skill `{IDLE_WRAP_SKILL}` now to capture what a compaction would lose and to clean up, "
        "then tell the architect in one or two lines what you captured."
    )


# CORE - WATCHER ---------------------------------------------------------------- #


def watch_until_idle(settings: Dict[str, Any], reader, transcript: Path, files: Tuple[Path, Path], name: str, clock: Clock) -> Optional[str]:
    """Watch the session until it is idle with unwrapped work, and give the wake message, or None when a newer watcher takes over, the give-up time passes, or the machine slept past the time to wake."""
    newest, progress_path = files
    idle_seconds = settings[IDLE_SECONDS]
    step = watching.step_seconds(idle_seconds, STEP_SECONDS)
    started = clock.now()
    progress = read_progress(progress_path)
    while watching.is_newest(newest, name) and clock.now() < started + settings[GIVE_UP_SECONDS]:
        read_more(reader, transcript, progress)
        idle = idle_for(progress, started, clock.now())
        if progress.is_unwrapped() and idle > idle_seconds + LATE_SECONDS:
            save_progress(progress_path, progress)
            return None
        if progress.is_unwrapped() and idle >= idle_seconds:
            progress.named_prompt = progress.write_prompt
            save_progress(progress_path, progress)
            return wake_message(idle)
        save_progress(progress_path, progress)
        clock.sleep(step)
    return None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch_session(session_id: str, transcript: str, wired_folder: Path, module_key: str, clock: Clock) -> Optional[str]:
    """Become the session's newest watcher and watch the session, with the settings of the module in the wired folder. Give the wake message, or None when the settings, the session, the transcript, or the reader cannot be used."""
    settings = read_watcher_settings(find_module_file(wired_folder, module_key, idle_wrap_settings.SETTINGS_FILE_NAME), idle_wrap_settings.OPTION_CHECKS)
    if settings is None or not transcript:
        return None
    try:
        reader = load_reader(settings[TRANSCRIPT_READER_KEY])
    except ImportError:
        return None
    files = state_files(settings[SESSIONS_FOLDER_KEY], session_id)
    if files is None:
        return None
    name = watching.take_over(files[0])
    return watch_until_idle(settings, reader, Path(transcript), files, name, clock)
