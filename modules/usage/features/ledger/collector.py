"""collector.py: add what a session's transcripts gained to the usage ledger, when a turn ends, when a worker ends, or when the session ends.

An action at an event of the agent reads the agent's own event input into a `UsageEvent` and calls `collect_event` with the settings file of its wired folder. The collector appends one line per prompt and one per worker to the ledger in the session's folder of the ledger's folder, keeps there its read state per transcript, and keeps a lock folder and a failure file in the ledger's folder. It never raises: a run that fails writes the failure file.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from functools import reduce
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from lib.sessions.flow import flow_in_effect, session_flow
from lib.sessions.folders import find_session_folder, is_valid_session_id, make_session_folder, started_of
from lib.transcripts.model import Cursor, Thread, TokenWeights
from lib.transcripts.readers import load_reader, token_weights

from . import usage_state
from .usage_ledger import KIND_PROMPT, KIND_WORKER, LABEL_KEYS, LEDGER_FILE_NAME, LINE_KEYS, figures, figures_of, has_content, merge_figures, subtract_call
from .usage_settings import LEDGER_FOLDER_KEY, PROFILE_KEY, PROJECT_KEY, SESSIONS_FOLDER_KEY, STARTING_FLOW_KEY, TRANSCRIPT_READER_KEY
from .usage_state import PROMPT_KEY, StoredStates, TranscriptState

# TYPES ---------------------------------------------------------------- #

ReadIncrement = Callable[[Path, Cursor], Tuple[Thread, Cursor]]


@dataclass(frozen=True)
class UsageEvent:
    """What an event of the agent tells the collector: the session and its transcript, and for a worker that ended, its transcript, its id, its type, and the id of the launch that started it."""

    session: str
    transcript: str
    worker_transcript: str = ""
    worker_id: str = ""
    worker_type: str = ""
    launch_id: str = ""


@dataclass
class UsageRun:
    """One run of the collector: the session, whether a turn ended, the transcripts to read, the worker's identity, the labels of every line, and the transcript reader's weights of the weighted figure, and the profile's sessions folder, which gives the session's start."""

    session: str
    turn_end: bool
    transcript: Optional[Path]
    labels: dict = field(default_factory=dict)
    weights: TokenWeights = field(default_factory=TokenWeights)
    worker_transcript: Optional[Path] = None
    worker_id: str = ""
    worker_type: str = ""
    launch_id: str = ""
    now: Optional[datetime] = None
    sessions_folder: Optional[Path] = None


# CONSTANTS ---------------------------------------------------------------- #

TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

# HELPERS - TIME AND LABELS ---------------------------------------------------------------- #


def collector_time(run: UsageRun) -> datetime:
    """Give the time of a run."""
    return run.now or datetime.now(timezone.utc)


def time_text(moment: datetime) -> str:
    """Give a moment as ISO 8601 text in UTC, to the second."""
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def flow_of(sessions_folder: str, session: str, starting_flow: str) -> Optional[str]:
    """Give the flow in effect in the session, or None when it has selected none and there is no starting flow, or its values file is damaged."""
    try:
        selected_flow = session_flow(Path(sessions_folder), session)
    except ValueError:
        return None
    flow, _is_starting_flow = flow_in_effect(selected_flow, starting_flow)
    return flow or None


def labels_of(profile: str, project: str, flow: Optional[str]) -> dict:
    """Give the labels of a line: each is None when it is empty."""
    return {"profile": profile or None, "project": project or None, "flow": flow}


# HELPERS - LINES ---------------------------------------------------------------- #


def build_line(kind: str, run: UsageRun, prompt: int, when: str, current: dict, extra: Optional[dict] = None) -> dict:
    """Give one ledger line with its keys in `LINE_KEYS` order."""
    values = {"kind": kind, "session": run.session, "prompt": prompt, "time": when}
    values.update(extra or {})
    values.update({key: run.labels.get(key) for key in LABEL_KEYS})
    values.update(figures_of(current))
    return {key: values[key] for key in LINE_KEYS if key in values}


def prompt_numbers(thread: Thread) -> List[int]:
    """Give the numbers of the prompts that the thread's items belong to."""
    items = [*thread.calls, *thread.tool_results, *thread.file_reads, *thread.skills]
    return sorted({item.prompt for item in items})


def record_launches(thread: Thread, state: TranscriptState) -> None:
    """Add the thread's worker launches to the state, keeping the newest `LAUNCHES_KEPT`."""
    for launch in thread.launches:
        state.launches[launch.tool_use_id] = launch.prompt
    for key in list(state.launches)[: max(len(state.launches) - usage_state.LAUNCHES_KEPT, 0)]:
        del state.launches[key]


def is_open(opened: Optional[dict], number: int) -> bool:
    """Say whether open figures are there and belong to the prompt of that number."""
    return opened is not None and opened[PROMPT_KEY] == number


def with_prompt(prompt: int, current: dict) -> dict:
    """Give figures with their prompt number, as the open figures are kept."""
    return {PROMPT_KEY: prompt, **figures_of(current)}


def apply_replaced_call(thread: Thread, state: TranscriptState, by_prompt: Dict[int, dict], weights: TokenWeights) -> None:
    """Take the replaced call's old tokens away from the figures of its prompt."""
    replaced = thread.replaces_call
    if replaced is None:
        return
    if state.open is not None and state.open[PROMPT_KEY] == replaced.prompt:
        state.open = with_prompt(replaced.prompt, subtract_call(state.open, replaced, weights))
    else:
        base = by_prompt.get(replaced.prompt) or figures(thread, replaced.prompt, weights)
        by_prompt[replaced.prompt] = subtract_call(base, replaced, weights)


# CORE - LINES OF A TRANSCRIPT ---------------------------------------------------------------- #


def prompt_lines(thread: Thread, cursor: Cursor, state: TranscriptState, run: UsageRun) -> List[dict]:
    """Give the prompt lines of an increment of the main transcript, with the state's open figures and launches updated. The prompt at the cursor stays open until its turn ends."""
    now = time_text(collector_time(run))
    times = {prompt.number: prompt.time for prompt in thread.prompts if prompt.time}
    record_launches(thread, state)
    by_prompt = {number: figures(thread, number, run.weights) for number in prompt_numbers(thread)}
    apply_replaced_call(thread, state, by_prompt, run.weights)
    previous_open, previous_time = state.open, state.open_time
    numbers = set(by_prompt) | ({previous_open[PROMPT_KEY]} if previous_open is not None else set())
    lines: List[dict] = []
    for number in sorted(numbers):
        parts = [figures_of(state.open)] if is_open(state.open, number) else []
        parts += [by_prompt[number]] if number in by_prompt else []
        if not parts:
            continue
        merged = reduce(merge_figures, parts)
        if number >= cursor.prompts:
            state.open = with_prompt(number, merged)
            continue
        if has_content(merged):
            when = times.get(number) or (previous_time if is_open(previous_open, number) else "") or now
            lines.append(build_line(KIND_PROMPT, run, number, when, merged))
        if is_open(state.open, number):
            state.open = None
    if cursor.prompts in times:
        state.open_time = times[cursor.prompts]
    elif not is_open(previous_open, cursor.prompts):
        state.open_time = ""
    if run.turn_end:
        if state.open is not None and has_content(figures_of(state.open)):
            number = state.open[PROMPT_KEY]
            when = times.get(number) or state.open_time or now
            lines.append(build_line(KIND_PROMPT, run, number, when, figures_of(state.open)))
        state.open = None
    return lines


def worker_line(thread: Thread, run: UsageRun, parent_prompt: int) -> Optional[dict]:
    """Give the line of a worker's increment, or None when the increment holds nothing."""
    if not (thread.calls or thread.tool_results or thread.file_reads or thread.skills):
        return None
    current = figures(thread, None, run.weights)
    if thread.replaces_call is not None:
        current = subtract_call(current, thread.replaces_call, run.weights)
    extra = {"worker": run.worker_id, "worker_type": run.worker_type}
    return build_line(KIND_WORKER, run, parent_prompt, time_text(collector_time(run)), current, extra)


# CORE - COLLECTING ---------------------------------------------------------------- #


def reset_if_shorter(state: TranscriptState, transcript: Path) -> None:
    """Start the state over when the transcript is shorter than the stored offset: the reader reads it again from the start, so the open prompt, its time, and the launches no longer apply."""
    if state.cursor.offset > transcript.stat().st_size:
        state.cursor = Cursor()
        state.open = None
        state.open_time = ""
        state.launches = {}


def read_transcript(stored: StoredStates, transcript: Path, read_increment: ReadIncrement, run: UsageRun, worker: bool) -> Tuple[TranscriptState, Thread, Cursor]:
    """Give the stored state of a transcript, marked with its session and whether it is a worker's, and the thread and cursor of what it gained since."""
    state = usage_state.read_state(stored, transcript)
    state.session, state.worker = run.session, worker
    reset_if_shorter(state, transcript)
    thread, cursor = read_increment(transcript, state.cursor)
    return state, thread, cursor


def collect_lines(run: UsageRun, read_increment: ReadIncrement, stored: StoredStates) -> Tuple[List[dict], List[TranscriptState]]:
    """Read the transcripts of a run, and give the lines to append and the states to write."""
    lines: List[dict] = []
    states: List[TranscriptState] = []
    launches: Dict[str, int] = {}
    if run.transcript is not None and run.transcript.is_file():
        state, thread, cursor = read_transcript(stored, run.transcript, read_increment, run, False)
        lines += prompt_lines(thread, cursor, state, run)
        state.cursor = cursor
        states.append(state)
        launches = state.launches
    if run.worker_transcript is not None and run.worker_transcript.is_file():
        state, thread, cursor = read_transcript(stored, run.worker_transcript, read_increment, run, True)
        line = worker_line(thread, run, launches.get(run.launch_id, 0))
        lines += [line] if line is not None else []
        state.cursor = cursor
        states.append(state)
    return lines, states


def append_lines(session_folder: Path, lines: List[dict]) -> None:
    """Append lines to a session's ledger in one write."""
    if not lines:
        return
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines)
    with open(session_folder / LEDGER_FILE_NAME, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def session_start(run: UsageRun) -> float:
    """Give the start time of the run's session: that of its folder in the sessions folder, else the run's time."""
    found = find_session_folder(run.sessions_folder, run.session) if run.sessions_folder is not None else None
    return collector_time(run).timestamp() if found is None else started_of(found)


def write_results(folder: Path, run: UsageRun, lines: List[dict], states: List[TranscriptState], stored: StoredStates) -> None:
    """Write what a run gained into the session's folder, the lines before the states. A run that gained nothing makes no folder."""
    if not (lines or states):
        return
    session_folder = make_session_folder(folder, run.session, session_start(run))
    append_lines(session_folder, lines)
    for state in states:
        usage_state.write_state(session_folder, state, stored)


def collect(run: UsageRun, read_increment: ReadIncrement, folder: Path, lock_wait_seconds: float) -> None:
    """Add what the run's transcripts gained to the ledger. A run that cannot take the lock within `lock_wait_seconds` does nothing, and a run that fails writes the failure file."""
    try:
        if not usage_state.acquire_lock(folder, lock_wait_seconds):
            return
    except OSError:
        return
    try:
        stored = usage_state.sweep_states(folder)
        lines, states = collect_lines(run, read_increment, stored)
        write_results(folder, run, lines, states, stored)
        usage_state.clear_failure(folder)
    except Exception as error:  # noqa: BLE001
        usage_state.record_failure(folder, error, collector_time(run))
    finally:
        usage_state.release_lock(folder)


# CORE - EVENTS ---------------------------------------------------------------- #


def path_of(text: str) -> Optional[Path]:
    """Give a path from an event's text, or None when it is empty."""
    return Path(text) if text else None


def run_of(event: UsageEvent, settings: Dict[str, Any], now: Optional[datetime] = None) -> Optional[UsageRun]:
    """Give the run that an event asks for, or None for an event with no valid session or no transcript."""
    transcript = path_of(event.transcript)
    if not is_valid_session_id(event.session) or transcript is None:
        return None
    worker = path_of(event.worker_transcript)
    flow = flow_of(settings[SESSIONS_FOLDER_KEY], event.session, settings[STARTING_FLOW_KEY])
    labels = labels_of(settings[PROFILE_KEY], settings[PROJECT_KEY], flow)
    return UsageRun(
        session=event.session,
        turn_end=worker is None,
        transcript=transcript,
        labels=labels,
        worker_transcript=worker,
        worker_id=event.worker_id,
        worker_type=event.worker_type,
        launch_id=event.launch_id,
        now=now,
        sessions_folder=Path(settings[SESSIONS_FOLDER_KEY]),
    )


def collect_event(event: Optional[UsageEvent], settings: Optional[Dict[str, Any]], lock_wait_seconds: float, now: Optional[datetime] = None) -> None:
    """Collect an event into the ledger that the settings name, with the transcript reader they name. An event or settings of no use do nothing, and a failure writes the failure file."""
    if settings is None or event is None:
        return
    folder = Path(settings[LEDGER_FOLDER_KEY])
    try:
        run = run_of(event, settings, now)
        if run is not None:
            reader = load_reader(settings[TRANSCRIPT_READER_KEY])
            collect(replace(run, weights=token_weights(reader)), reader.read_increment, folder, lock_wait_seconds)
    except Exception as error:  # noqa: BLE001
        usage_state.record_failure(folder, error, now or datetime.now(timezone.utc))
