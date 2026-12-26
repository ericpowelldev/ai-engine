"""A lock folder with an owner and an age: a process holds the lock while the folder exists, the folder names the process in its owner file, and a lock whose owner is gone, or that is older than the age limit its user states, is stale and is broken."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import errno
import os
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from lib.files.files import once_closed

# CONSTANTS ---------------------------------------------------------------- #

LOCK_OWNER_FILE = "owner"
LOCK_STAGING_SUFFIX = ".staging"
LOCK_POLL_SECONDS = 0.1
# The errors of moving a folder to a place that a held lock takes.
HELD_LOCK_ERRORS = frozenset({errno.EEXIST, errno.ENOTEMPTY})
WINDOWS_QUERY_LIMITED_INFORMATION = 0x1000
WINDOWS_INVALID_PARAMETER = 87
WINDOWS_STILL_ACTIVE = 259

# HELPERS - PROCESSES ---------------------------------------------------------------- #


def posix_process_exists(pid: int) -> bool:
    """Say whether a process with this id exists, by the signal-0 probe. A process of another user still exists."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def windows_process_exists(pid: int) -> bool:
    """Say whether a process with this id is running, through `OpenProcess` and its exit code. `os.kill` is no probe on Windows."""
    import ctypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(WINDOWS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ctypes.get_last_error() != WINDOWS_INVALID_PARAMETER
    try:
        code = ctypes.c_ulong()
        if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code)):
            return True
        return code.value == WINDOWS_STILL_ACTIVE
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def process_exists(pid: int) -> Optional[bool]:
    """Say whether a process exists, or None when the probe cannot tell."""
    try:
        return windows_process_exists(pid) if os.name == "nt" else posix_process_exists(pid)
    except (OSError, ValueError, AttributeError):
        return None


# HELPERS - LOCK FOLDER ---------------------------------------------------------------- #


def lock_owner(lock: Path) -> Optional[int]:
    """Give the process id that the lock folder names as its owner, or None when it names none."""
    try:
        pid = int((lock / LOCK_OWNER_FILE).read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None
    return pid if pid > 0 else None


def remove_lock_folder(lock: Path) -> None:
    """Remove a lock folder and the owner file in it. Raises `OSError` when the folder stays."""
    try:
        once_closed((lock / LOCK_OWNER_FILE).unlink)
    except OSError:
        pass
    once_closed(lambda: os.rmdir(lock))


def place_lock(lock: Path) -> None:
    """Move a folder that already holds the owner's id into the lock's place in one step, so that no lock is ever seen without its owner. Raises `FileExistsError` when the lock is held, also when its holder let it go right after."""
    staging = lock.with_name(f"{lock.name}.{os.getpid()}-{threading.get_ident()}{LOCK_STAGING_SUFFIX}")
    try:
        staging.mkdir(exist_ok=True)
        (staging / LOCK_OWNER_FILE).write_text(str(os.getpid()), encoding="ascii")
        os.rename(staging, lock)
    except OSError as error:
        try:
            remove_lock_folder(staging)
        except OSError:
            pass
        # Windows refuses the move while the holder's folder is going away.
        if lock.exists() or error.errno in HELD_LOCK_ERRORS or (os.name == "nt" and isinstance(error, PermissionError)):
            raise FileExistsError(lock)
        raise


def lock_is_stale(lock: Path, now: float, stale_seconds: float) -> bool:
    """Say whether a lock is abandoned: its owner process is gone, or it is older than the age limit (the rule that holds when the owner cannot be told)."""
    owner = lock_owner(lock)
    if owner is not None and process_exists(owner) is False:
        return True
    return now - lock.stat().st_mtime > stale_seconds


def remove_stale_lock(lock: Path, now: float, stale_seconds: float) -> bool:
    """Remove the lock when it is stale, and say whether the lock is gone."""
    try:
        if not lock_is_stale(lock, now, stale_seconds):
            return False
        remove_lock_folder(lock)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True


# CORE - LOCK ---------------------------------------------------------------- #


def acquire_lock(
    lock: Path,
    wait_seconds: float,
    stale_seconds: float,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Take the lock folder, whose parent must exist, waiting up to `wait_seconds`, and tell whether it was taken. A stale lock is broken and taken."""
    deadline = clock() + wait_seconds
    while True:
        try:
            place_lock(lock)
            return True
        except FileExistsError:
            pass
        except OSError:
            return False
        if remove_stale_lock(lock, clock(), stale_seconds):
            continue
        if clock() >= deadline:
            return False
        sleep(LOCK_POLL_SECONDS)


def release_lock(lock: Path) -> None:
    """Remove the lock folder, leaving a missing one as it is."""
    try:
        remove_lock_folder(lock)
    except OSError:
        pass
