"""collect_event.py: the hook script for Claude that adds what a session's transcripts gained to the usage ledger, on Stop, SubagentStop, and SessionEnd.

The hook's JSON arrives on standard input. A Stop or SessionEnd input names the session and its transcript. A SubagentStop input also names the subagent's transcript, its id, and its type, and the subagent's metadata beside its transcript names the launch that started it.
It prints nothing and always exits 0, so that it never holds a session up or blocks it.

Usage: run.sh run --wired <wired folder> <entry name> collect <wired folder> <lock wait seconds>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

from lib.files.python_file import load_python_file
from lib.transcripts.readers import load_reader

LEDGER_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "ledger"

collector = load_python_file(LEDGER_FOLDER / "collector.py", once=True)
UsageEvent = collector.UsageEvent
collect_event = collector.collect_event
usage_settings = load_python_file(LEDGER_FOLDER / "usage_settings.py", once=True)
TRANSCRIPT_READER_KEY = usage_settings.TRANSCRIPT_READER_KEY
script_usage_settings = usage_settings.script_usage_settings

# CONSTANTS ---------------------------------------------------------------- #

TURN_EVENTS = ("Stop", "SessionEnd")
SUBAGENT_STOP_EVENT = "SubagentStop"

# HELPERS ---------------------------------------------------------------- #


def text_of(data: dict, key: str) -> str:
    """Give a text field of the hook's input, or an empty text."""
    value = data.get(key)
    return value if isinstance(value, str) else ""


def subagent_meta(settings: dict, subagent_transcript: str) -> dict:
    """Give the metadata of a subagent's transcript, read by the transcript reader that the settings name."""
    return load_reader(settings[TRANSCRIPT_READER_KEY]).read_worker_meta(Path(subagent_transcript))


# CORE - HOOK INPUT ---------------------------------------------------------------- #


def event_of(data: dict, settings: dict) -> Optional[UsageEvent]:
    """Give the event of a hook's input, or None for an input of no use."""
    name, session, transcript = text_of(data, "hook_event_name"), text_of(data, "session_id"), text_of(data, "transcript_path")
    if name in TURN_EVENTS:
        return UsageEvent(session, transcript)
    subagent_transcript = text_of(data, "agent_transcript_path")
    if name != SUBAGENT_STOP_EVENT or not subagent_transcript:
        return None
    meta = subagent_meta(settings, subagent_transcript)
    worker_type = text_of(data, "agent_type") or text_of(meta, "agentType")
    return UsageEvent(session, transcript, subagent_transcript, text_of(data, "agent_id"), worker_type, text_of(meta, "toolUseId"))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Collect the hook's event into the ledger that the settings of the script's entry in the wired folder given name. Anything of no use, or any failure outside the collector, does nothing."""
    try:
        wired_folder, lock_wait = Path(sys.argv[1]), float(sys.argv[2])
        settings = script_usage_settings(wired_folder, os.environ)
        data = json.loads(sys.stdin.read())
        if settings is not None and isinstance(data, dict):
            collect_event(event_of(data, settings), settings, lock_wait)
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(0)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
