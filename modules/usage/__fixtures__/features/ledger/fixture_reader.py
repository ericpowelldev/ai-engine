"""A transcript reader of a fixture format, one JSON object per line, each with a `kind`.

The kinds: `prompt` (with its `time` and `text`), `call` (`id`, `model`, `input`, `cache_write`, `cache_read`, `output`), `read` (`path`, `chars`), `tool` (`tool`, `chars`), `skill` (`name`), `launch` (`id`), and in a worker's transcript `meta` (`worker_type`, `launch_id`).
A worker's transcript is `<session transcript without its suffix>/workers/<worker id>.jsonl`. Two calls with one id are one call, and the later one counts.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional, Tuple

from lib.transcripts.model import Call, Cursor, FileRead, Prompt, Session, SkillUse, Thread, TokenWeights, ToolResult, WorkerLaunch

# CONSTANTS ---------------------------------------------------------------- #

WORKERS_FOLDER = "workers"
SUFFIX = ".jsonl"
READ_TOOL = "read"
# Weights that differ by kind, so that a figure weighted by other weights shows.
TOKEN_WEIGHTS = TokenWeights(input=1, cache_write=2, cache_read=0.5, output=3)

# HELPERS ---------------------------------------------------------------- #


def add_item(thread: Thread, calls: Dict[str, Call], item: dict, prompts: int) -> int:
    """Add one item of the fixture format to a thread, and give the number of the current prompt."""
    kind = item.get("kind")
    if kind == "prompt":
        prompts += 1
        thread.prompts.append(Prompt(prompts, "", item.get("time", "")))
    elif kind == "call":
        calls[item["id"]] = Call(item["model"], item["input"], item["cache_write"], item["cache_read"], item["output"], prompts, item["id"])
    elif kind == "read":
        thread.file_reads.append(FileRead(item["path"], prompts))
        thread.tool_results.append(ToolResult(READ_TOOL, item["chars"], prompts, item["path"]))
    elif kind == "tool":
        thread.tool_results.append(ToolResult(item["tool"], item["chars"], prompts))
    elif kind == "skill":
        thread.skills.append(SkillUse(item["name"], prompts))
    elif kind == "launch":
        thread.launches.append(WorkerLaunch(item["id"], prompts))
    elif kind == "meta":
        thread.agent_type, thread.launch_id = item["worker_type"], item["launch_id"]
    return prompts


# CORE - READER ---------------------------------------------------------------- #


def latest_prompt(path: Path) -> Optional[str]:
    """Give the `text` of the last prompt, or None when there is none or the file cannot be read."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    items = [json.loads(line) for line in lines if line.strip()]
    return next((item.get("text", "") for item in reversed(items) if item.get("kind") == "prompt"), None)


def read_increment(path: Path, cursor: Cursor) -> Tuple[Thread, Cursor]:
    """Read the whole lines that a transcript gained since a cursor."""
    data = Path(path).read_bytes()
    if cursor.offset > len(data):
        cursor = Cursor()
    end = data.rfind(b"\n") + 1
    thread, calls, prompts = Thread(name=Path(path).stem), {}, cursor.prompts
    for line in data[cursor.offset : max(end, cursor.offset)].decode("utf-8").splitlines():
        if line.strip():
            prompts = add_item(thread, calls, json.loads(line), prompts)
    thread.calls = list(calls.values())
    last_call, last_id = cursor.last_call, cursor.last_message_id
    if thread.calls:
        if thread.calls[0].message_id == cursor.last_message_id:
            thread.replaces_call = cursor.last_call
        last_call, last_id = thread.calls[-1], thread.calls[-1].message_id
    return thread, Cursor(max(end, cursor.offset), prompts, last_id, last_call)


def read_thread(path: Path) -> Thread:
    """Read one whole transcript."""
    return read_increment(path, Cursor())[0]


def worker_transcript(path: Path, worker_id: str) -> Path:
    """Give the transcript of one worker beside its session's transcript."""
    return Path(path).with_suffix("") / WORKERS_FOLDER / f"{worker_id}{SUFFIX}"


def read_session(path: Path) -> Session:
    """Read a session and its workers. Raises ValueError when the session made no model call."""
    main = read_thread(path)
    if not main.calls:
        raise ValueError(f"{path} holds no model call")
    workers = [read_thread(worker) for worker in sorted((Path(path).with_suffix("") / WORKERS_FOLDER).glob(f"*{SUFFIX}"))]
    return Session(main=main, workers=workers)


def read_worker_meta(path: Path) -> dict:
    """Give no metadata: the fixture workers have none."""
    return {}
