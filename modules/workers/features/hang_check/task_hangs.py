"""How the hang check judges a background task: by its output, or by its age when its output file is not known.

- A task with a known output file has hung once nothing was written to that file for the wait. When the file's first line ends with the path of an existing file, a write to that file counts too, since a command can send its output elsewhere and print only where.
- A task whose output file is not known, or is not there, has hung once it has been listed for the wait.
A hang that was named is due again after the repeat time, and one judged by its output only when something was also written after it was named: a silent server is so named once.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from typing import List, Optional

from lib.names.system_paths import native_path
from lib.options.number_checks import is_number
from lib.sessions import watching

# TYPES ---------------------------------------------------------------- #


@dataclass
class RunningTask:
    """One running background task: the time it was first listed, its command, and its output file, each text empty when it is not known."""

    first_seen: float
    command: str = ""
    output_path: str = ""


@dataclass
class Hang:
    """One hung thing: the key it is named by, its words in the wake message, and the time of its last output when it is judged by that."""

    key: str
    words: str
    last_output: Optional[float] = None


# CONSTANTS ---------------------------------------------------------------- #

NANOSECONDS = 1_000_000_000
# How much of an output file is read to find its first line. A longer first line names no file.
FIRST_LINE_BYTES = 4096
# Where an absolute path can begin in a line: at a drive or at a single slash that no path, drive, or word runs into.
PATH_START = re.compile(r"(?<![\w./\\-])(?<!\b[A-Za-z]:)(?:[A-Za-z]:[\\/]|/)(?![\\/])")
# What can stand around a path at the end of a line without being part of it.
PATH_WRAPPING = " \t\r\n\"'`"
# The temporary folder as a shell of POSIX names it, which on Windows is no path that Python can open.
SHELL_TEMPORARY_FOLDER = "/tmp/"
# The longest command that a wake message shows.
SHOWN_COMMAND_CHARS = 200
CUT_MARK = "..."

# HELPERS ---------------------------------------------------------------- #


def one_line(command: str) -> str:
    """Give a command on one line, cut to the length that a wake message shows."""
    flat = " ".join(command.split())
    return flat if len(flat) <= SHOWN_COMMAND_CHARS else flat[: SHOWN_COMMAND_CHARS - len(CUT_MARK)] + CUT_MARK


def task_label(name: str, command: str) -> str:
    """Give the words that name a task: its identifier, with its command when it is known."""
    shown = one_line(command)
    return f"background task {name} ({shown})" if shown else f"background task {name}"


def written_at(path: str) -> float:
    """Give the time of the last write of a file, or zero when it cannot be read."""
    return watching.last_write(path)[1] / NANOSECONDS


def first_line(path: str) -> str:
    """Give the first line of a file, or an empty text when it is still being written, is too long, or cannot be read. Only the file's start is read."""
    try:
        with open(path, "rb") as handle:
            line = handle.readline(FIRST_LINE_BYTES)
    except OSError:
        return ""
    return line.decode("utf-8", errors="replace") if line.endswith(b"\n") else ""


def spellings(path: str) -> List[str]:
    """Give the ways to open a path that a command printed: as this system writes it, and, for one in a shell's temporary folder, in the temporary folder of this process."""
    ways = [native_path(path)]
    if path.startswith(SHELL_TEMPORARY_FOLDER):
        ways.append(os.path.join(tempfile.gettempdir(), path[len(SHELL_TEMPORARY_FOLDER) :]))
    return ways


def file_at_end(line: str) -> str:
    """Give the existing file whose absolute path ends a line, or an empty text when there is none. A path can hold spaces, so the longest one that exists counts."""
    text = line.strip(PATH_WRAPPING)
    paths = (path for start in PATH_START.finditer(text) for path in spellings(text[start.start() :]))
    return next(filter(os.path.isfile, paths), "")


# CORE - JUDGING TASKS ---------------------------------------------------------------- #


def last_output(path: str) -> float:
    """Give the time of a task's last output, to its output file or to the file that its first line names, or zero when its output file is not known or not there."""
    own = written_at(path) if path else 0.0
    named = file_at_end(first_line(path)) if own else ""
    return max(own, written_at(named)) if named else own


def task_hang(name: str, task: RunningTask, now: float, since: float, wait: float) -> Optional[Hang]:
    """Give the hang of a running background task, or None: judged by its last output, or by the time it was first listed when its output is not known."""
    output = last_output(task.output_path)
    if output > now + wait:  # a time far ahead comes from a wrong clock, while one just ahead is a write during this look
        output = 0.0
    if now - max(output or task.first_seen, since) < wait:
        return None
    key, label = f"task-{name}", task_label(name, task.command)
    if output:
        return Hang(key, f"{label} has written nothing for {watching.minutes(now - output)}", output)
    return Hang(key, f"{label} has been running for {watching.minutes(now - task.first_seen)}")


def is_due(hang: Hang, named: object, now: float, repeat: float) -> bool:
    """Tell whether a hang may be named, given the time it was last named, if it ever was."""
    if not is_number(named):
        return True
    return now - named >= repeat and (hang.last_output is None or hang.last_output > named)
