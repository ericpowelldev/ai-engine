"""Stopping a process with every process that it started, and a run that is stopped so at its time limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import signal
import subprocess
from typing import Any, Optional, Sequence, Union

# CONSTANTS ---------------------------------------------------------------- #

# How long the program of Windows that ends a process tree is waited for.
TREE_STOP_SECONDS = 10
# How long the output of a stopped run is waited for: a process that left the run can hold it open.
DRAIN_SECONDS = 1

# HELPERS ---------------------------------------------------------------- #


def stop_windows_tree(pid: int) -> None:
    """End a process and all that descend from it by `taskkill`, since Windows has no process groups to signal."""
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TREE_STOP_SECONDS)
    except (OSError, subprocess.SubprocessError):
        pass


# CORE - PROCESS TREE ---------------------------------------------------------------- #


def stop_process_tree(process: subprocess.Popen) -> None:
    """Kill a process and every process it started, which outside of Windows needs a start with `start_new_session`, and at least the process itself when the others cannot be reached."""
    if hasattr(os, "killpg"):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            process.kill()
        return
    stop_windows_tree(process.pid)
    process.kill()


def run_within(words: Union[str, Sequence[str]], timeout_seconds: float, given: Optional[Any] = None, own_session: bool = True, **options: Any) -> subprocess.CompletedProcess:
    """Run a command as `subprocess.run` does, with what is given on its standard input or nothing, and capture its output; the options may name another `stdin` or `stderr`. At the time limit, every process of the run is stopped before `TimeoutExpired` is raised, since one that holds the output open would be waited for. A command that may ask on the terminal gets no session of its own, and outside of Windows only its own process is then stopped at the limit."""
    streams = {"stdin": subprocess.DEVNULL if given is None else subprocess.PIPE, "stderr": subprocess.PIPE}
    process = subprocess.Popen(words, stdout=subprocess.PIPE, start_new_session=own_session, **{**streams, **options})
    try:
        output, errors = process.communicate(given, timeout=timeout_seconds)
    except BaseException:
        stop_process_tree(process)
        try:
            process.communicate(timeout=DRAIN_SECONDS)
        except (subprocess.TimeoutExpired, ValueError):
            pass
        raise
    return subprocess.CompletedProcess(words, process.returncode, output, errors)
