"""A transcript reader of a fixture format: a worker's transcript is `<session transcript without its suffix>/<worker id>.json`, a JSON list with the context of each model call."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path

from lib.transcripts.model import Call, Thread

# CORE - READER ---------------------------------------------------------------- #


def worker_transcript(path: Path, worker_id: str) -> Path:
    """Give the transcript of one worker beside its session's transcript."""
    return Path(path).with_suffix("") / f"{worker_id}.json"


def read_thread(path: Path) -> Thread:
    """Read one transcript as a thread whose calls carry the listed contexts as input."""
    contexts = json.loads(Path(path).read_text(encoding="utf-8"))
    return Thread(name=Path(path).stem, calls=[Call("model", context, 0, 0, 0) for context in contexts])


def latest_prompt(path: Path):
    """Give no message: a list of contexts holds none."""
    return None


def read_increment(path: Path, cursor):
    """Not read by the limits."""
    raise NotImplementedError


def read_session(path: Path):
    """Not read by the limits."""
    raise NotImplementedError


def read_worker_meta(path: Path) -> dict:
    """Give no metadata: the fixture workers have none."""
    return {}
