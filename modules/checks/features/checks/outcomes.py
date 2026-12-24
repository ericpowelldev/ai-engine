"""What a check does on a finding, by the values of its field `on_finding`, and what one run of a check gave."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Outcome:
    """What one run of a check gave: `pass`, `finding` with the message for the agent, `warning` for a finding that stops nothing whatever its check does on one, or `failed` with one line that says why the check gave no answer."""

    kind: str
    message: str = ""


# CONSTANTS ---------------------------------------------------------------- #

ON_FINDING_BLOCKS = "blocks"
ON_FINDING_CORRECTS = "corrects"
ON_FINDING_PAUSES = "pauses"
ON_FINDING_WARNS = "warns"
# Every value of `on_finding`, from the softest to the hardest.
ON_FINDING_VALUES = (ON_FINDING_WARNS, ON_FINDING_CORRECTS, ON_FINDING_PAUSES, ON_FINDING_BLOCKS)
# The values whose finding stops the action.
STOPPING_VALUES = (ON_FINDING_PAUSES, ON_FINDING_BLOCKS)

OUTCOME_FAILED = "failed"
OUTCOME_FINDING = "finding"
OUTCOME_PASS = "pass"
OUTCOME_WARNING = "warning"

# CORE - OUTCOMES ---------------------------------------------------------------- #


def stops_action(check: dict, outcome: Outcome) -> bool:
    """Tell whether the outcome of a check stops the action: a finding of a check that blocks, or that pauses."""
    return outcome.kind == OUTCOME_FINDING and check["on_finding"] in STOPPING_VALUES
