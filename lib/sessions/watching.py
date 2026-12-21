"""The small parts that every watcher shares: the clock, the waits, an event's text fields, the newest-runner mark, and the look at a file's last write."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass
class Clock:
    """The time and the sleep that a watcher waits with, which a test replaces."""

    now: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep


# CONSTANTS ---------------------------------------------------------------- #

SECONDS_PER_MINUTE = 60
# The shortest sleep between two looks, so that a wait of zero still sleeps.
SHORTEST_STEP_SECONDS = 0.05

# CORE - WATCH TIMING ---------------------------------------------------------------- #


def text_of(event: Mapping[str, object], key: str) -> str:
    """Give a text field of an event, or an empty text when it is missing or not text."""
    value = event.get(key)
    return value if isinstance(value, str) else ""


def step_seconds(wait: float, longest_step: float) -> float:
    """Give the sleep between two looks: a tenth of the wait, at most the longest step and at least the shortest."""
    return min(longest_step, max(wait / 10, SHORTEST_STEP_SECONDS))


def minutes(seconds: float) -> str:
    """Give a time as whole minutes in words, at least one."""
    count = max(1, int(seconds // SECONDS_PER_MINUTE))
    return f"{count} minute" if count == 1 else f"{count} minutes"


def take_over(path: Path) -> str:
    """Make this run the newest runner that a file names, which tells the run before it to stop, and give its name."""
    name = uuid.uuid4().hex
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(name, encoding="utf-8")
    return name


def is_newest(path: Path, name: str) -> bool:
    """Tell whether a file still names this run as the newest runner."""
    try:
        return Path(path).read_text(encoding="utf-8") == name
    except OSError:
        return False


def last_write(path: Path) -> Tuple[int, int]:
    """Give the size and the time of the last write of a file, which show whether it changed since it was read, or zeros when it cannot be read."""
    try:
        status = Path(path).stat()
    except OSError:
        return 0, 0
    return status.st_size, status.st_mtime_ns
