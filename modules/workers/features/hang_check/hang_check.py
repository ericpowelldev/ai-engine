"""The hang check's watcher, which wakes a session when a worker or a background task has hung.

A brand's watcher file turns each event of the agent into a `SessionEvent` and calls `watch_session` with it and the wired folder. One watcher runs per session: a call that finds a live watcher of its session only keeps what the event tells, and any other call becomes the watcher.
The watcher reads the settings file of `hang_settings.py`, keeps its state in the folder `hang-check/` of the session's folder, and reads the transcripts of the session and its workers through the transcript reader that the settings name.
What counts as hung, with every wait counted from no earlier than the watcher's start or the machine's last wake:
- A worker that has started and not stopped, and whose transcript has had nothing new for the wait. A worker whose transcript shows a call that starts another worker, still waiting for its result, is not hung.
- A background task that the session's latest list of running tasks still shows, and that `task_hangs.py` judges as hung by its output, or by its age when its output file is not known.
Each hang is named once, and again only when `is_due` of `task_hangs.py` says so, after the repeat time. The watcher ends quietly once nothing has been in flight for `IDLE_EXIT_SECONDS`, and at the give-up time.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from baseline.features.wired_folder.places import find_module_file
from lib.files.files import once_closed, write_whole
from lib.forms.handed import text_of
from lib.options.number_checks import is_number
from lib.options.settings_file import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY
from lib.sessions import watching
from lib.sessions.folders import is_valid_session_id, make_session_folder
from lib.sessions.watchers import GIVE_UP_SECONDS, read_watcher_settings
from lib.sessions.watching import Clock
from lib.transcripts.model import Cursor
from lib.transcripts.readers import load_reader

from . import hang_settings
from .hang_settings import HANG_SECONDS, REPEAT_SECONDS
from .task_hangs import Hang, RunningTask, is_due, task_hang

# TYPES ---------------------------------------------------------------- #


@dataclass
class SessionEvent:
    """What one event of the agent tells of its session: the session, its transcript, whether a new process of the session began, a worker that started or stopped, and the list of running background tasks when the event has one, each identifier with the task's command."""

    session_id: str
    transcript: str
    new_process: bool = False
    worker_started: str = ""
    worker_stopped: str = ""
    running_tasks: Optional[Dict[str, str]] = None


@dataclass
class HangFiles:
    """The files of one session's check: its newest watcher's name, that watcher's last beat, the hangs named so far, the running tasks, and the folder of the workers, which holds one record file for each worker."""

    newest: Path
    beat: Path
    said: Path
    tasks: Path
    workers: Path


@dataclass
class Tracking:
    """What the watcher knows of one transcript: where its read stopped, the file's last write, the time of its latest entry, and the calls in it that start a worker."""

    cursor: Cursor = field(default_factory=Cursor)
    written: Tuple[int, int] = (0, 0)
    last_active: float = 0.0
    launches: Set[str] = field(default_factory=set)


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


def worker_records(folder: Path) -> Dict[str, dict]:
    """Give the record of each worker in the folder, skipping a file that cannot be read."""
    records = {}
    for path in sorted(folder.glob(f"*{RECORD_SUFFIX}")):
        record = read_json(path)
        if record:
            records[path.name[: -len(RECORD_SUFFIX)]] = record
    return records


def start_times(records: Dict[str, dict]) -> Dict[str, float]:
    """Give the start time of each worker whose record has one."""
    return {worker: float(record["started"]) for worker, record in records.items() if is_number(record.get("started"))}


def forget_workers(folder: Path) -> None:
    """Remove every worker record in the folder."""
    for path in folder.glob(f"*{RECORD_SUFFIX}"):
        once_closed(lambda: path.unlink(missing_ok=True))


def read_seconds(path: Path, key: str) -> float:
    """Give the time that a file of the check holds under a key, or zero when it holds none."""
    value = read_json(path).get(key)
    return float(value) if is_number(value) else 0.0


def check_files(sessions_folder: str, session_id: str) -> Optional[HangFiles]:
    """Give the check files of a session, making its folder when there is none. None for an identifier that is not safe as a folder name, or when the folder cannot be had."""
    try:
        session = make_session_folder(Path(sessions_folder), session_id)
    except OSError:
        return None
    if session is None:
        return None
    folder = session / STATE_SUBFOLDER
    return HangFiles(folder / "newest", folder / "beat.json", folder / "said.json", folder / "tasks.json", folder / "workers")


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


def note_tasks(files: HangFiles, running: Dict[str, str], now: float) -> None:
    """Note the running tasks of a list, each with the time it was first listed and its command."""
    before = read_json(files.tasks).get("running")
    known = before if isinstance(before, dict) else {}
    write_json(files.tasks, {"at": now, "running": {task: known.get(task, now) for task in running}, "commands": running})


def note_event(files: HangFiles, event: SessionEvent, now: float) -> None:
    """Keep what the event tells. A new process of the session runs none of the workers and tasks of the old one, so they are forgotten."""
    if event.new_process:
        forget_workers(files.workers)
        note_tasks(files, {}, now)
    if event.worker_started:
        note_worker(files, event.worker_started, False, now)
    if event.worker_stopped:
        note_worker(files, event.worker_stopped, True, now)
    if event.running_tasks is not None:
        note_tasks(files, event.running_tasks, now)


# CORE - JUDGING ---------------------------------------------------------------- #


class SessionWatch:
    """The session's workers and tasks as last read, and what they show."""

    def __init__(self, reader, transcript: Path, files: HangFiles):
        """Watch the session whose transcript is at the path."""
        self.reader, self.transcript, self.files = reader, transcript, files
        self.tracking: Dict[str, Tracking] = {}
        self.own_tracking = Tracking()
        # The output file of each background task that a transcript read so far tells of, by the task's identifier.
        self.outputs: Dict[str, str] = {}

    def refresh(self, transcript: Path, tracking: Tracking) -> None:
        """Read what a transcript gained since the last read, when it changed."""
        written = watching.last_write(transcript)
        if written in (tracking.written, (0, 0)):
            return
        try:
            thread, tracking.cursor = self.reader.read_increment(transcript, tracking.cursor)
        except OSError:
            return
        tracking.written = written
        tracking.last_active = max(tracking.last_active, thread.last_timestamp)
        tracking.launches.update(launch.tool_use_id for launch in thread.launches)
        self.outputs.update({task.task_id: task.output_path for task in thread.background_tasks})

    def refresh_worker(self, worker: str, started: float) -> Tracking:
        """Read what a worker's transcript gained since the last read, and give what the watcher knows of it."""
        tracking = self.tracking.setdefault(worker, Tracking(last_active=started))
        self.refresh(self.reader.worker_transcript(self.transcript, worker), tracking)
        return tracking

    def find_outputs(self, tasks: Iterable[str]) -> None:
        """Look for the output files of tasks that are not known yet: in the session's own transcript, then in those of its workers, the stopped ones too, since a worker's command can outlive it. With none missing, nothing is read."""
        wanted = set(tasks)
        if wanted <= self.outputs.keys():
            return
        self.refresh(self.transcript, self.own_tracking)
        for worker, started in start_times(worker_records(self.files.workers)).items():
            if wanted <= self.outputs.keys():
                return
            self.refresh_worker(worker, started)

    def open_workers(self) -> Dict[str, float]:
        """Give each worker that started and has not stopped, with its start time."""
        records = worker_records(self.files.workers)
        return start_times({worker: record for worker, record in records.items() if record.get("stopped") is None})

    def running_tasks(self) -> Dict[str, RunningTask]:
        """Give each task that the latest list shows running, with the time it was first listed, its command, and its output file as far as they are known."""
        state = read_json(self.files.tasks)
        running, commands = state.get("running"), state.get("commands")
        if not isinstance(running, dict):
            return {}
        seen = {task: float(at) for task, at in running.items() if is_number(at)}
        self.find_outputs(seen)
        return {task: RunningTask(at, text_of(commands, task) if isinstance(commands, dict) else "", self.outputs.get(task, "")) for task, at in seen.items()}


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


def look(watch: SessionWatch, now: float, since: float, wait: float, give_up: float) -> Tuple[List[Hang], bool]:
    """Give the session's hangs, and whether anything is in flight: a started worker or a running task."""
    hangs: List[Optional[Hang]] = []
    workers = {worker: started for worker, started in watch.open_workers().items() if now - started < give_up}
    for worker, started in workers.items():
        hangs.append(worker_hang(worker, watch.refresh_worker(worker, started), now, since, wait))
    tasks = watch.running_tasks()
    hangs += [task_hang(name, task, now, since, wait) for name, task in tasks.items()]
    return [hang for hang in hangs if hang is not None], bool(workers or tasks)


def wake_message(hangs: List[Hang]) -> str:
    """Give the message that wakes the session about its hangs."""
    return f"{LABEL_START} {'; '.join(hang.words for hang in hangs)}. {LABEL_END}"


def due(files: HangFiles, hangs: List[Hang], now: float, repeat: float) -> List[Hang]:
    """Give the hangs that may be named now, and note them as named."""
    said = read_json(files.said)
    fresh = [hang for hang in hangs if is_due(hang, said.get(hang.key), now, repeat)]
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
        once_closed(lambda: files.beat.unlink(missing_ok=True))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch_session(event: SessionEvent, wired_folder: Path, module_key: str, clock: Clock) -> Optional[str]:
    """Keep what the event tells, and watch the session unless a watcher already does, with the settings of the module in the wired folder. Give the wake message, or None."""
    settings = read_watcher_settings(find_module_file(wired_folder, module_key, hang_settings.SETTINGS_FILE_NAME), hang_settings.OPTION_CHECKS)
    if settings is None or not event.transcript:
        return None
    now = clock.now()
    files = check_files(settings[SESSIONS_FOLDER_KEY], event.session_id)
    if files is None:
        return None
    note_event(files, event, now)
    try:
        reader = load_reader(settings[TRANSCRIPT_READER_KEY])
    except ImportError:
        return None
    if has_live_watcher(files, now, watching.step_seconds(settings[HANG_SECONDS], STEP_SECONDS)):
        return None
    name = watching.take_over(files.newest)
    try:
        return watch_until_hang(settings, SessionWatch(reader, Path(event.transcript), files), name, clock)
    finally:
        stop_beating(files, name)
