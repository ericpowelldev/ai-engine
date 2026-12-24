"""The facts that a check can ask for in its field `needs`: their names, reading those that some checks need, and the text in which a script gets its own."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Dict, Iterable, Mapping, Optional

from lib.transcripts.readers import load_reader

# CONSTANTS ---------------------------------------------------------------- #

NEEDS_FIELD = "needs"

NEW_TEXT = "new_text"
OLD_TEXT = "old_text"
PROMPT = "prompt"
FACTS = (NEW_TEXT, OLD_TEXT, PROMPT)

# CORE - FACTS ---------------------------------------------------------------- #


def latest_prompt(reader_path: str, transcript_path: str) -> Optional[str]:
    """Give the architect's latest message in a session's transcript through the reader at a path, or None without a reader or a transcript. A reader that cannot be loaded raises `ImportError`."""
    if not reader_path or not transcript_path:
        return None
    return load_reader(reader_path).latest_prompt(Path(transcript_path))


def read_fact(sources: Mapping[str, Callable[[], Optional[str]]], name: str) -> Optional[str]:
    """Read one fact from its source, or give None when it has no source, or the source fails or knows no text."""
    try:
        value = sources[name]() if name in sources else None
    except Exception:  # noqa: BLE001
        # A fact that cannot be read is not known, and the script of the check says what follows from that.
        return None
    return value if isinstance(value, str) else None


def gather_facts(checks: Iterable[dict], sources: Mapping[str, Callable[[], Optional[str]]]) -> Dict[str, Optional[str]]:
    """Read, once each, the facts that at least one of the checks needs."""
    needed = dict.fromkeys(name for check in checks for name in check[NEEDS_FIELD])
    return {name: read_fact(sources, name) for name in needed}


def input_of(check: dict, facts: Mapping[str, Optional[str]]) -> Optional[bytes]:
    """Give the standard input of a check's script: one JSON object of the facts that the check needs, in ASCII, so that a script reads it alike under every encoding, or None for a check that needs none."""
    needs = check[NEEDS_FIELD]
    return json.dumps({name: facts.get(name) for name in needs}).encode("ascii") if needs else None
