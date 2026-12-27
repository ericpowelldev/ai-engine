"""What the wrap can know of a session: what it wrote and ran, the folder it started in, and the wrap's settings, each with what is missing when it cannot be read.

Without the settings, the in-use time is the beginning of all time, so that everything that is not the session's own counts as in use. Without the transcript, nothing but a name with the session's identifier shows what is its own.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Mapping, Optional, Sequence, Tuple, TypeVar

from baseline.features.entry.script_session import ScriptSessionError, script_wired_module_folder
from lib.names.system_paths import native_path, one_spelling
from lib.transcripts.model import Thread
from lib.transcripts.readers import load_reader

from ..values.session_origin import SessionOrigin, read_origin
from .leftovers import SessionTraces, gather_traces, path_key
from .wrap_settings import SETTINGS_FILE_NAME, WrapSettings, read_wrap_settings

# TYPES ---------------------------------------------------------------- #

Found = TypeVar("Found")


@dataclass(frozen=True)
class WrappedSession:
    """The session that is wrapped: its identifier, its folder, and the time it began, or only the time to look back to when no session is known."""

    since: float
    session_id: str = ""
    folder: Optional[Path] = None


@dataclass
class Evidence:
    """What was found out about a session: the proof of what it made, the files that it wrote, the folder it started in, the wrap's settings as they are used, and one phrase for each thing that is missing."""

    traces: SessionTraces = field(default_factory=SessionTraces)
    written: List[str] = field(default_factory=list)
    is_transcript_read: bool = False
    start_folder: str = ""
    leftover_patterns: Tuple[str, ...] = ()
    in_use_since: float = 0.0
    missing: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

SECONDS_PER_HOUR = 3600

# HELPERS ---------------------------------------------------------------- #


def attempted(name: str, read: Callable[[], Found], fallback: Found, missing: List[str]) -> Found:
    """Give what a reading function finds, or else the fallback, with one phrase on what failed added to what is missing."""
    try:
        return read()
    except Exception as error:  # the wrap prints what it can, so no part that breaks ends it
        missing.append(f"{name} ({' '.join(str(error).split()) or type(error).__name__})")
        return fallback


def written_paths(threads: Sequence[Thread], traces: SessionTraces) -> List[str]:
    """Give each file that the session wrote once, sorted, as its threads spelled it."""
    named = dict.fromkeys(native_path(item.path) for thread in threads for item in thread.written_files)
    spelled = {path_key(path): one_spelling(path) for path in named if os.path.isabs(path) and traces.wrote(path)}
    return sorted(spelled.values())


# CORE - EVIDENCE ---------------------------------------------------------------- #


def find_settings(environ: Mapping[str, str]) -> Optional[WrapSettings]:
    """Read the wrap's settings from the session's wired folder, or give None when they cannot be read."""
    try:
        return read_wrap_settings(script_wired_module_folder(environ) / SETTINGS_FILE_NAME)
    except ScriptSessionError:
        return None


def transcript_obstacle(session: WrappedSession, settings: Optional[WrapSettings], origin: Optional[SessionOrigin]) -> str:
    """Say what keeps the session's transcript from being read, or give an empty text."""
    if session.folder is None:
        return "no session is known"
    if origin is None:
        return "nothing says where the session started"
    if not origin.transcript_path:
        return "the session's start gave no path of it"
    return "" if settings and settings.transcript_reader else "no transcript reader is known"


def read_threads(reader_path: str, transcript_path: str) -> List[Thread]:
    """Read the threads of a session, the main one first, raising whatever the brand's reader raises."""
    session = load_reader(reader_path).read_session(Path(transcript_path))
    return [session.main, *session.workers]


def gather_evidence(session: WrappedSession, environ: Mapping[str, str], now: float) -> Evidence:
    """Find out what there is to know of a session, with a phrase for each thing that is missing."""
    evidence = Evidence()
    settings = find_settings(environ)
    if settings is None:
        evidence.missing.append("the wrap's settings, so whatever is not the session's own counts as in use")
    else:
        evidence.leftover_patterns = settings.leftover_patterns
        evidence.in_use_since = now - settings.in_use_hours * SECONDS_PER_HOUR
    origin = read_origin(session.folder) if session.folder else None
    evidence.start_folder = origin.folder if origin else ""

    name = "the session's transcript, so the files and commands of the session are not known"
    threads: List[Thread] = []
    obstacle = transcript_obstacle(session, settings, origin)
    if obstacle:
        evidence.missing.append(f"{name} ({obstacle})")
    else:
        threads = attempted(name, lambda: read_threads(settings.transcript_reader, origin.transcript_path), [], evidence.missing)
    evidence.is_transcript_read = bool(threads)
    evidence.traces = gather_traces(threads, session.session_id, session.since)
    evidence.written = written_paths(threads, evidence.traces)
    return evidence
