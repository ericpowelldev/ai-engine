"""limit_rules.py: when a worker is over a limit, and what it is told: the tier of a worker, the steps of the soft token limit, the turn limit, and the guard against a worker starting a worker."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

from lib.files.python_file import load_python_file
from lib.forms.worker_tiers import WORKER_TIERS, is_worker_tier

limit_settings = load_python_file(Path(__file__).resolve().parent / "limit_settings.py", once=True)
SOFT_TOKEN_LIMIT = limit_settings.SOFT_TOKEN_LIMIT
SOFT_TOKEN_STEP = limit_settings.SOFT_TOKEN_STEP
TURN_LIMIT = limit_settings.TURN_LIMIT

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Verdict:
    """What a limit says to a worker: a note that goes on beside the work, or a block that stops the call, with the words in both cases."""

    text: str
    block: bool


# CONSTANTS ---------------------------------------------------------------- #

GUARD_TEXT = "A worker cannot start a worker. Do the work yourself, or report back what you need."

# The tier that a worker counts as when its type names no tier.
UNNAMED_TIER = WORKER_TIERS[-1]
TYPE_SEPARATOR = "-"

# CORE - TIERS ---------------------------------------------------------------- #


def tier_of_worker(worker_type: str) -> str:
    """Give the tier that a worker's type names as its last part after a hyphen, such as `worker-md`, or the largest tier for any other type."""
    last_part = worker_type.rsplit(TYPE_SEPARATOR, 1)[-1]
    return last_part if TYPE_SEPARATOR in worker_type and is_worker_tier(last_part) else UNNAMED_TIER


# CORE - SOFT TOKEN LIMIT ---------------------------------------------------------------- #


def step_reached(context: int, limit: int, step: int) -> int:
    """Give how many steps a context has passed: 0 below the limit, 1 from the limit, and one more for each whole step above it."""
    return 0 if context < limit else 1 + (context - limit) // step


def token_note_text(context: int, step: int) -> str:
    """Give the note of a step of the soft token limit."""
    return f"Soft token limit, step {step}: your context is now {context} tokens. Finish what you are doing and report back soon, so your work is not lost."


def token_verdict(context: int, limits: Dict[str, int], noted_step: int) -> Tuple[Optional[Verdict], int]:
    """Give the note of the newest step that a context has passed above the step noted before, or none, with the step to keep as noted. The soft limit never blocks."""
    step = step_reached(context, limits[SOFT_TOKEN_LIMIT], limits[SOFT_TOKEN_STEP])
    if step <= noted_step:
        return None, noted_step
    return Verdict(token_note_text(context, step), block=False), step


# CORE - TURN LIMIT ---------------------------------------------------------------- #


def turn_block_text(calls: int) -> str:
    """Give the words of the block of the turn limit."""
    return f"Turn limit reached: you have made {calls} model calls. Make no more tool calls. Report now what you did and what is left."


def turn_verdict(calls: int, limits: Dict[str, int]) -> Optional[Verdict]:
    """Block once a worker's model calls have reached a turn limit above zero."""
    limit = limits[TURN_LIMIT]
    if limit == 0 or calls < limit:
        return None
    return Verdict(turn_block_text(calls), block=True)
