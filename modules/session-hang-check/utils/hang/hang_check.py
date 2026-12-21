"""The hang check's watcher, which wakes a session when a worker or a background command has hung.

A brand's watcher file turns each event of the agent into a `SessionEvent` and calls `watch_session` with it and the wired folder. One watcher runs per session: a call that finds a live watcher of its session only keeps what the event tells, and any other call becomes the watcher.
The watcher reads the settings file of `hang_settings.py`, keeps its state in the folder `hang-check/` of the session's folder in the state folder, and reads the workers' transcripts through the transcript reader that the settings name.
What counts as hung, with every wait counted from no earlier than the watcher's start or the machine's last wake:
- A worker that has started and not stopped, and whose transcript has had nothing new for the wait. A worker whose transcript shows a call that starts another worker, still waiting for its result, is not hung.
- A background command that the session's latest list of running commands still shows, and that has been listed for the wait.
Each hang is named once, and again only when it is still there after the repeat time. The watcher ends quietly once nothing has been in flight for `IDLE_EXIT_SECONDS`, and at the give-up time.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from lib.files.files import write_whole
from lib.files.python_file import load_python_file
from lib.sessions import watching
from lib.sessions.values import is_valid_session_id, session_folder
from lib.sessions.watching import Clock
from lib.transcripts.model import Cursor
from lib.transcripts.readers import load_reader

hang_settings = load_python_file(Path(__file__).resolve().parent / "hang_settings.py", once=True)
GIVE_UP_SECONDS = hang_settings.GIVE_UP_SECONDS
HANG_SECONDS = hang_settings.HANG_SECONDS
REPEAT_SECONDS = hang_settings.REPEAT_SECONDS
STATE_FOLDER = hang_settings.STATE_FOLDER
TRANSCRIPT_READER = hang_settings.TRANSCRIPT_READER

# TYPES ---------------------------------------------------------------- #


@dataclass
class SessionEvent:
    """What one event of the agent tells of its session: the session, its transcript, whether a new process of the session began, a worker that started or stopped, and the list of running background commands when the event has one."""

    session_id: str
    transcript: str
    new_process: bool = False
    worker_started: str = ""
    worker_stopped: str = ""
    running_commands: Optional[List[str]] = None


@dataclass
class HangFiles:
    """The files of one session's check: its newest watcher's name, that watcher's last beat, the hangs named so far, the running commands, and the folder of the workers, which holds one record file for each worker."""

    newest: Path
    beat: Path
    said: Path
    commands: Path
    workers: Path


@dataclass
class Tracking:
    """What the watcher knows of one worker's transcript: where its read stopped, the file's last write, the time of its latest entry, and the calls in it that start a worker."""

    cursor: Cursor = field(default_factory=Cursor)
    written: Tuple[int, int] = (0, 0)
    last_active: float = 0.0
    launches: Set[str] = field(default_factory=set)


@dataclass
class Hang:
    """One hung thing: the key it is named by once, and its words in the wake message."""

    key: str
    words: str


# CONSTANTS ---------------------------------------------------------------- #

STATE_SUBFOLDER = "hang-check"
# How long a watcher goes on with nothing in flight before it ends.
IDLE_EXIT_SECONDS = 5 * 60
# The longest sleep between two looks.
STEP_SECONDS = 60
# How far past its step a look may come before the watcher takes the machine to have slept, and counts every wait again.
LATE_SECONDS = 5 * 60
# How many steps a watcher's beat stays fresh, after which another call takes over.
BEAT_STEPS = 3
LABEL_START = "Hang check:"
LABEL_END = (
    "Check each one, then stop it or restart its work, unless it is a watch or a server that is meant to run long. "
    "Then tell the architect in one or two lines what hung and what you did."
)
RECORD_SUFFIX = ".json"

# HELPERS ---------------------------------------------------------------- #


def read_json(path: Path) -> dict:
    """Give the JSON object of a file, or an empty one when it cannot be read."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def write_json(path: Path, value: dict) -> None:
    """Write a JSON object to a file of the check in one step, so that a reader never sees a half-written file. The temporary file does not end in the record suffix."""
    write_whole(path, json.dumps(value))


def is_number(value: object) -> bool:
    """Tell whether a value is a number, not a true or false value."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def worker_records(folder: Path) -> Dict[str, dict]:
    """Give the record of each worker in the folder, skipping a file that cannot be read."""
    records = {}
    for path in sorted(folder.glob(f"*{RECORD_SUFFIX}")):
        record = read_json(path)
        if record:
            records[path.name[: -len(RECORD_SUFFIX)]] = record
    return records


def forget_workers(folder: Path) -> None:
    """Remove every worker record in the folder."""
    for path in folder.glob(f"*{RECORD_SUFFIX}"):
        path.unlink(missing_ok=True)


def read_seconds(path: Path, key: str) -> float:
    """Give the time that a file of the check holds under a key, or zero when it holds none."""
    value = read_json(path).get(key)
    return float(value) if is_number(value) else 0.0


def check_files(state_folder: str, session_id: str) -> Optional[HangFiles]:
    """Give the check files of a session, or None for an identifier that is not safe as a folder name."""
    session = session_folder(Path(state_folder), session_id)
    if session is None:
        return None
    folder = session / STATE_SUBFOLDER
    return HangFiles(folder / "newest", folder / "beat.json", folder / "said.json", folder / "commands.json", folder / "workers")


# CORE - KEEPING EVENTS ---------------------------------------------------------------- #


def note_worker(files: HangFiles, worker: str, stopped: bool, now: float) -> None:
    """Note the start or the stop of a worker in the worker's own record file, so that no two workers write the same file."""
    if not is_valid_session_id(worker):
        return
    path = files.workers / f"{worker}{RECORD_SUFFIX}"
    record = read_json(path) or {"started": now, "stopped": None}
    if stopped:
        record["stopped"] = now
    write_json(path, record)


def note_commands(files: HangFiles, running: List[str], now: float) -> None:
    """Note the running commands of a list, each with the time it was first listed."""
    before = read_json(files.commands).get("running")
    known = before if isinstance(before, dict) else {}
    write_json(files.commands, {"at": now, "running": {command: known.get(command, now) for command in running}})


def note_event(files: HangFiles, event: SessionEvent, now: float) -> None:
    """Keep what the event tells. A new process of the session runs none of the workers and commands of the old one, so they are forgotten."""
    if event.new_process:
        forget_workers(files.workers)
        note_commands(files, [], now)
    if event.worker_started:
        note_worker(files, event.worker_started, False, now)
    if event.worker_stopped:
        note_worker(files, event.worker_stopped, True, now)
    if event.running_commands is not None:
        note_commands(files, event.running_commands, now)


# CORE - JUDGING ---------------------------------------------------------------- #


class SessionWatch:
    """The session's workers and commands as last read, and what they show."""

    def __init__(self, reader, transcript: Path, files: HangFiles):
        """Watch the session whose transcript is at the path."""
        self.reader, self.transcript, self.files = reader, transcript, files
        self.tracking: Dict[str, Tracking] = {}

    def refresh_worker(self, worker: str, started: float) -> Tracking:
        """Read what a worker's transcript gained since the last read, when it changed."""
        tracking = self.tracking.setdefault(worker, Tracking(last_active=started))
        transcript = self.reader.worker_transcript(self.transcript, worker)
        written = watching.last_write(transcript)
        if written != tracking.written and written != (0, 0):
            try:
                thread, tracking.cursor = self.reader.read_increment(transcript, tracking.cursor)
            except OSError:
                return tracking
            tracking.written = written
            tracking.last_active = max(tracking.last_active, thread.last_timestamp)
            tracking.launches.update(launch.tool_use_id for launch in thread.launches)
        return tracking

    def open_workers(self) -> Dict[str, float]:
        """Give each worker that started and has not stopped, with its start time."""
        found = {}
        for worker, record in worker_records(self.files.workers).items():
            if record.get("stopped") is None and is_number(record.get("started")):
                found[worker] = float(record["started"])
        return found

    def running_commands(self) -> Dict[str, float]:
        """Give each command that the latest list shows running, with the time it was first listed."""
        running = read_json(self.files.commands).get("running")
        if not isinstance(running, dict):
            return {}
        return {command: float(seen) for command, seen in running.items() if is_number(seen)}


def starts_worker(tracking: Tracking) -> bool:
    """Tell whether a worker's transcript shows a call that starts another worker and still waits for its result, so the worker waits on that worker."""
    return any(call in tracking.cursor.pending for call in tracking.launches)


def worker_hang(worker: str, tracking: Tracking, now: float, since: float, wait: float) -> Optional[Hang]:
    """Give the hang of a worker whose transcript has been quiet too long, or None."""
    if starts_worker(tracking) or now - max(tracking.last_active, since) < wait:
        return None
    pending = sorted({use.tool for use in tracking.cursor.pending.values()})
    doing = "a call of " + ", ".join(pending) if pending else "a model call"
    return Hang(worker, f"worker {worker} has written nothing for {watching.minutes(now - tracking.last_active)}, in the middle of {doing}")


def command_hang(command: str, first_seen: float, now: float, since: float, wait: float) -> Optional[Hang]:
    """Give the hang of a background command that the session's list has shown running for the wait, or None."""
    if now - max(first_seen, since) < wait:
        return None
    return Hang(f"command-{command}", f"background command {command} has been running for {watching.minutes(now - first_seen)}")


def look(watch: SessionWatch, now: float, since: float, wait: float, give_up: float) -> Tuple[List[Hang], bool]:
    """Give the session's hangs, and whether anything is in flight: a started worker or a running command."""
    hangs: List[Optional[Hang]] = []
    workers = {worker: started for worker, started in watch.open_workers().items() if now - started < give_up}
    for worker, started in workers.items():
        hangs.append(worker_hang(worker, watch.refresh_worker(worker, started), now, since, wait))
    commands = watch.running_commands()
    hangs += [command_hang(command, first_seen, now, since, wait) for command, first_seen in commands.items()]
    return [hang for hang in hangs if hang is not None], bool(workers or commands)


def wake_message(hangs: List[Hang]) -> str:
    """Give the message that wakes the session about its hangs."""
    return f"{LABEL_START} {'; '.join(hang.words for hang in hangs)}. {LABEL_END}"


def due(files: HangFiles, hangs: List[Hang], now: float, repeat: float) -> List[Hang]:
    """Give the hangs not named in the last repeat time, and note them as named."""
    said = read_json(files.said)
    fresh = [hang for hang in hangs if not is_number(said.get(hang.key)) or now - said[hang.key] >= repeat]
    if fresh:
        said.update({hang.key: now for hang in fresh})
        write_json(files.said, said)
    return fresh


# CORE - WATCHER ---------------------------------------------------------------- #


def has_live_watcher(files: HangFiles, now: float, step: float) -> bool:
    """Tell whether a watcher of the session beat recently enough to still be watching."""
    return files.newest.exists() and 0 <= now - read_seconds(files.beat, "at") <= BEAT_STEPS * step


def watch_until_hang(settings: Dict[str, Any], watch: SessionWatch, name: str, clock: Clock) -> Optional[str]:
    """Watch the session until something hangs, and give the wake message, or None once nothing is in flight or the watcher's time is up. A look that comes much later than its step means that the machine slept, so every wait counts again from then."""
    files, wait, give_up = watch.files, settings[HANG_SECONDS], settings[GIVE_UP_SECONDS]
    step = watching.step_seconds(wait, STEP_SECONDS)
    started = clock.now()
    since = last_look = quiet_from = started
    while watching.is_newest(files.newest, name) and clock.now() < started + give_up:
        now = clock.now()
        if now - last_look > step + LATE_SECONDS:
            since = now
        last_look = now
        write_json(files.beat, {"at": now})
        hangs, in_flight = look(watch, now, since, wait, give_up)
        fresh = due(files, hangs, now, settings[REPEAT_SECONDS])
        if fresh:
            return wake_message(fresh)
        if in_flight:
            quiet_from = now
        elif now - quiet_from >= IDLE_EXIT_SECONDS:
            return None
        clock.sleep(step)
    return None


def stop_beating(files: HangFiles, name: str) -> None:
    """Clear the beat of a watcher that ends, so that the next event starts a new one at once."""
    if watching.is_newest(files.newest, name):
        files.beat.unlink(missing_ok=True)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch_session(event: SessionEvent, wired_folder: Path, entry_name: str, clock: Clock) -> Optional[str]:
    """Keep what the event tells, and watch the session unless a watcher already does, with the settings of the module's entry in the wired folder. Give the wake message, or None."""
    settings = hang_settings.read_hang_settings(wired_folder, entry_name)
    files = check_files(settings[STATE_FOLDER], event.session_id) if settings else None
    if settings is None or files is None or not event.transcript:
        return None
    now = clock.now()
    note_event(files, event, now)
    try:
        reader = load_reader(settings[TRANSCRIPT_READER])
    except ImportError:
        return None
    if has_live_watcher(files, now, watching.step_seconds(settings[HANG_SECONDS], STEP_SECONDS)):
        return None
    name = watching.take_over(files.newest)
    try:
        return watch_until_hang(settings, SessionWatch(reader, Path(event.transcript), files), name, clock)
    finally:
        stop_beating(files, name)
