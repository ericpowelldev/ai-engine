"""limit_rules.py: when a worker is over a limit, and what it is told: the tier of a worker, the steps of the soft token limit, the turn limit, and the guard against a worker starting a worker. It also holds the parts of a brief, and what the session is told of a brief that lacks one or is too long."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from lib.forms.worker_tiers import WORKER_TIERS, is_worker_tier

from .limit_settings import SOFT_TOKENS, TOKEN_STEP, TURNS

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Verdict:
    """What a limit says to the agent that makes a call: a note that goes on beside the work, or a block that stops the call, with the words in both cases."""

    text: str
    block: bool


# CONSTANTS ---------------------------------------------------------------- #

GUARD_TEXT = "A worker cannot start a worker. Do the work yourself, or report back what you need."

# The tier that a worker counts as when its type names no tier.
UNNAMED_TIER = WORKER_TIERS[-1]
TYPE_SEPARATOR = "-"

# The parts of a brief, in the order that they are written in. Each opens a line with its name and a colon.
BRIEF_PARTS = ("Goal", "Files", "Do", "Never", "Done when", "Return")
# A line that opens with a part's name and a colon, after a mark of a list or a heading, and with or without the marks of bold.
PART_LINE_FORM = r"^[ \t]*(?:(?:[-*+]|\d+[.)]|#+)[ \t]+)?[*_]*{name}[*_]*:"
MISSING_PARTS_NOTE = "The brief for `{worker}` lacks these parts: {parts}. The worker runs on. Write every part in the next brief."
LONG_BRIEF_NOTE = "The brief for `{worker}` has {size} characters, over the limit of {limit}. The worker runs on. Keep the next brief shorter."

# CORE - TIERS ---------------------------------------------------------------- #


def tier_of_worker(worker_type: str) -> str:
    """Give the tier that a worker's type names as its last part after a hyphen, such as `worker-md`, or the largest tier for any other type."""
    last_part = worker_type.rsplit(TYPE_SEPARATOR, 1)[-1]
    return last_part if TYPE_SEPARATOR in worker_type and is_worker_tier(last_part) else UNNAMED_TIER


# CORE - SOFT TOKEN LIMIT ---------------------------------------------------------------- #


def step_reached(context: int, limit: int, step: int) -> int:
    """Give how many steps a context has passed: 0 below the limit or with a limit of zero, which is none, 1 from the limit, and one more for each whole step above it."""
    return 0 if not limit or context < limit else 1 + (context - limit) // step


def token_note_text(context: int, step: int) -> str:
    """Give the note of a step of the soft token limit."""
    return f"Soft token limit, step {step}: your context is now {context} tokens. Finish what you are doing and report back soon, so your work is not lost."


def token_verdict(context: int, limits: Dict[str, int], noted_step: int) -> Tuple[Optional[Verdict], int]:
    """Give the note of the newest step that a context has passed above the step noted before, or none, with the step to keep as noted. The soft limit never blocks."""
    step = step_reached(context, limits[SOFT_TOKENS], limits[TOKEN_STEP])
    if step <= noted_step:
        return None, noted_step
    return Verdict(token_note_text(context, step), block=False), step


# CORE - TURN LIMIT ---------------------------------------------------------------- #


def turn_block_text(calls: int) -> str:
    """Give the words of the block of the turn limit."""
    return f"Turn limit reached: you have made {calls} model calls. Make no more tool calls. Report now what you did and what is left."


def turn_verdict(calls: int, limits: Dict[str, int]) -> Optional[Verdict]:
    """Block once a worker's model calls have reached a turn limit above zero."""
    limit = limits[TURNS]
    if limit == 0 or calls < limit:
        return None
    return Verdict(turn_block_text(calls), block=True)


# CORE - BRIEF ---------------------------------------------------------------- #


def missing_parts(brief: str) -> List[str]:
    """List the parts that no line of a brief opens with, whatever the case of the name."""
    return [name for name in BRIEF_PARTS if not re.search(PART_LINE_FORM.format(name=name), brief, re.IGNORECASE | re.MULTILINE)]


def brief_verdict(worker_type: str, brief: str, limit: int) -> Optional[Verdict]:
    """Note the parts that a brief lacks and a size over a limit above zero, or give none for a brief that is whole and short enough."""
    notes = []
    missing = missing_parts(brief)
    if missing:
        notes.append(MISSING_PARTS_NOTE.format(worker=worker_type, parts=", ".join(missing)))
    if limit and len(brief) > limit:
        notes.append(LONG_BRIEF_NOTE.format(worker=worker_type, size=len(brief), limit=limit))
    return Verdict("\n".join(notes), block=False) if notes else None
