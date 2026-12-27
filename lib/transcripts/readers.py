"""Loading a transcript reader from the path of its Python file, as the place of a transcript reader gives it.

A reader fills the neutral model of a session's transcript and has each function of `READER_FUNCTIONS`:
- `latest_prompt(path)` gives the text of the newest message of the architect, read from the transcript's end, or None when there is none or the file cannot be read.
- `read_increment(path, cursor)` gives the thread of what a read from a cursor added, and the new cursor.
- `read_session(path)` gives the session with its workers' threads, and raises `ValueError` when the session made no model call.
- `read_thread(path)` gives one whole transcript as a thread.
- `read_worker_meta(path)` gives the metadata of a worker's transcript as an object, empty when it has none.
- `worker_transcript(path, worker_id)` gives the path of a worker's transcript beside its session's transcript.

A thread lists each background task that it started in `background_tasks`, with the file of its output. A reader whose transcripts do not tell that file leaves the task out.

A reader may also state `TOKEN_WEIGHTS`, a `TokenWeights` of the model with a number of 0 or more for each kind: the weights of its brand's tokens in the weighted figure. A reader that states none gets `TokenWeights()`, which counts every kind alike.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
from dataclasses import astuple
from pathlib import Path
from types import ModuleType

from lib.files.python_file import load_python_file
from lib.transcripts.model import TokenWeights

# CONSTANTS ---------------------------------------------------------------- #

READER_FUNCTIONS = ("latest_prompt", "read_increment", "read_session", "read_thread", "read_worker_meta", "worker_transcript")
READER_WEIGHTS = "TOKEN_WEIGHTS"
READER_MODULE_PREFIX = "lib_transcript_reader_"

# HELPERS ---------------------------------------------------------------- #


def _valid_weights(weights: object) -> bool:
    """Say whether stated weights are a `TokenWeights` with a number of 0 or more for each kind."""
    return isinstance(weights, TokenWeights) and all(
        isinstance(weight, (int, float)) and not isinstance(weight, bool) and weight >= 0 for weight in astuple(weights)
    )


def _module_name(path: Path) -> str:
    """Name the module of a reader by its resolved path, so that one file loads once and two files never share a name."""
    return READER_MODULE_PREFIX + hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:16]


# CORE - TRANSCRIPT READERS ---------------------------------------------------------------- #


def load_reader(path) -> ModuleType:
    """Load the transcript reader at the path of its Python file, once per file. Raises `ImportError` for a missing file, for a reader that lacks a function of `READER_FUNCTIONS`, or for one whose stated weights are not valid."""
    resolved = Path(path).resolve()
    if not resolved.is_file():
        raise ImportError(f"no transcript reader at {resolved}")
    module = load_python_file(resolved, _module_name(resolved), once=True)
    missing = [function for function in READER_FUNCTIONS if not callable(getattr(module, function, None))]
    if missing:
        raise ImportError(f"the transcript reader at {resolved} has no {', '.join(missing)}")
    if hasattr(module, READER_WEIGHTS) and not _valid_weights(getattr(module, READER_WEIGHTS)):
        raise ImportError(f"the transcript reader at {resolved} states {READER_WEIGHTS} that are not a TokenWeights of numbers of 0 or more")
    return module


def token_weights(reader: ModuleType) -> TokenWeights:
    """Give the weights that a loaded reader states, or `TokenWeights()` when it states none."""
    return getattr(reader, READER_WEIGHTS, None) or TokenWeights()
