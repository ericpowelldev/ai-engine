"""The pauses of a session: a finding of a check that pauses stops an action once, and the same action of the same agent passes that check from then on.

The record of a pause is one empty file, named by a hash of the check, the agent, and the action. It is made only when it is not there, so of two runs at once only one pauses.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import Callable, List, Mapping, Optional, Sequence, Tuple

from .action import Action
from .facts import NEW_TEXT, read_fact
from .outcomes import ON_FINDING_PAUSES, OUTCOME_FINDING, OUTCOME_PASS, OUTCOME_WARNING, Outcome

# CONSTANTS ---------------------------------------------------------------- #

PAUSES_SUBFOLDER = "pauses"

# HELPERS ---------------------------------------------------------------- #


def _is_pause(check: dict, outcome: Outcome) -> bool:
    """Tell whether an outcome is a finding of a check that pauses."""
    return check["on_finding"] == ON_FINDING_PAUSES and outcome.kind == OUTCOME_FINDING


def _make_record(record: Path) -> bool:
    """Make the record of a pause, telling whether it was not there yet. Raises OSError when it cannot be made."""
    record.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(record, "x", encoding="utf-8"):
            return True
    except FileExistsError:
        return False


# CORE - PAUSES ---------------------------------------------------------------- #


def action_identity(action: Action, facts: Mapping[str, Optional[str]]) -> List[str]:
    """Give what makes an action the same one: its command, else its file with the text the file will have, else its file with the agent's own input where that text is not known."""
    if action.command:
        return ["command", action.command]
    new_text = facts[NEW_TEXT] if NEW_TEXT in facts else read_fact(action.fact_sources, NEW_TEXT)
    return ["input", action.file, action.raw_input] if new_text is None else ["text", action.file, new_text]


def pause_name(check_name: str, worker_id: str, identity: Sequence[str]) -> str:
    """Name the record of a pause by the check, the agent, and the action, as one hash."""
    return hashlib.sha256(json.dumps([check_name, worker_id, *identity]).encode("ascii")).hexdigest()


def settled_pause(outcome: Outcome, record: Optional[Path]) -> Outcome:
    """Give the outcome of a pause by its record: the finding when the record is made now, a pass when it was there, and a warning when there can be none, so that a pause never becomes a block."""
    try:
        is_first = None if record is None else _make_record(record)
    except OSError:
        is_first = None
    if is_first is None:
        return replace(outcome, kind=OUTCOME_WARNING)
    return outcome if is_first else Outcome(OUTCOME_PASS)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def settle_pauses(results: Sequence[Tuple[dict, Outcome]], action: Action, facts: Mapping[str, Optional[str]], folder_of_checks: Callable[[], Optional[Path]]) -> List[Tuple[dict, Outcome]]:
    """Settle each finding of a check that pauses by the session's records, and leave every other outcome as it is. The folder is asked for only when there is such a finding."""
    if not any(_is_pause(check, outcome) for check, outcome in results):
        return list(results)
    identity = action_identity(action, facts)
    folder = folder_of_checks()
    settled: List[Tuple[dict, Outcome]] = []
    for check, outcome in results:
        if _is_pause(check, outcome):
            record = None if folder is None else folder / PAUSES_SUBFOLDER / pause_name(check["name"], action.worker_id, identity)
            outcome = settled_pause(outcome, record)
        settled.append((check, outcome))
    return settled
