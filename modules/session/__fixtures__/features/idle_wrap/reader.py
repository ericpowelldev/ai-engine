"""A transcript reader of the tests, which reads a small fixture format into the neutral model of a session's transcript.

Each line of a fixture transcript is one JSON object with `time` in seconds, and one of: `prompt` (a prompt of the architect), `call` with `tool` (a tool call, which waits for its result) and optionally `writes` (a written file), `command` (the text of a shell command), `skill` (a used skill), or `launch` (a call that starts a worker), and `result` (the result of a call).
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Tuple

from lib.transcripts.model import Command, Cursor, PendingUse, Session, SkillUse, Thread, WorkerLaunch, WrittenFile

# CONSTANTS ---------------------------------------------------------------- #

WORKERS_FOLDER = "workers"

# HELPERS ---------------------------------------------------------------- #


def add_call(thread: Thread, pending: dict, entry: dict, prompt: int, seconds: float) -> None:
    """Record a tool call and what it does."""
    call, tool = str(entry["call"]), str(entry.get("tool", ""))
    if "writes" in entry:
        thread.written_files.append(WrittenFile(entry["writes"], tool, prompt, seconds))
    if "command" in entry:
        thread.commands.append(Command(entry["command"], tool, prompt, seconds))
    if "skill" in entry:
        thread.skills.append(SkillUse(entry["skill"], prompt, seconds))
    if entry.get("launch"):
        thread.launches.append(WorkerLaunch(call, prompt, seconds))
    pending[call] = PendingUse(tool, "", prompt, seconds)


# CORE - READER ---------------------------------------------------------------- #


def latest_prompt(path: Path) -> Optional[str]:
    """Give the `prompt` of the last line that has one, or None when there is none or the file cannot be read."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    entries = [json.loads(line) for line in lines]
    return next((str(entry["prompt"]) for entry in reversed(entries) if "prompt" in entry), None)


def read_increment(path: Path, cursor: Cursor) -> Tuple[Thread, Cursor]:
    """Read a fixture transcript from a cursor. The thread holds only what this read added."""
    data = Path(path).read_bytes()
    thread, pending, prompts = Thread(name=Path(path).stem), dict(cursor.pending), cursor.prompts
    for line in data[cursor.offset :].decode("utf-8").splitlines():
        entry = json.loads(line)
        seconds = float(entry["time"])
        thread.last_timestamp = max(thread.last_timestamp, seconds)
        if "prompt" in entry:
            prompts += 1
        elif "call" in entry:
            add_call(thread, pending, entry, prompts, seconds)
        elif "result" in entry:
            pending.pop(str(entry["result"]), None)
    return thread, Cursor(len(data), prompts, "", None, pending)


def read_thread(path: Path) -> Thread:
    """Read a whole fixture transcript as a thread."""
    return read_increment(path, Cursor())[0]


def read_session(path: Path) -> Session:
    """Read a fixture transcript as a session, with the workers whose transcripts lie beside it."""
    workers = sorted(worker_transcript(path, "any").parent.glob("*.jsonl"))
    return Session(main=read_thread(path), workers=[read_thread(worker) for worker in workers])


def worker_transcript(path: Path, worker_id: str) -> Path:
    """Give the path of a worker's fixture transcript beside its session's transcript."""
    return Path(path).with_suffix("") / WORKERS_FOLDER / f"{worker_id}.jsonl"


def read_worker_meta(path: Path) -> dict:
    """Give no metadata: the fixture workers have none."""
    return {}
