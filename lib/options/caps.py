"""The caps on content: a soft cap, the one hard cap, the size to cut to, and the warning for a size over a cap. A cap of 0 or None is no cap. A cap only warns, and never leaves content out."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional

from lib.options.headroom import is_headroom_percent, with_headroom

# CONSTANTS ---------------------------------------------------------------- #

# The key of a limits object that holds how far below a cap a cut goes, as a percentage.
CUT_PERCENT_KEY = "cut_percent"

CHARACTERS = "characters"

# HELPERS ---------------------------------------------------------------- #


def _over_text(what: str, size: int, cap: int, cap_name: str, unit: str) -> str:
    """Say that a size is over a cap."""
    return f"{what} has {size} {unit}, over the {cap_name} of {cap}"


def _cut_text(cap: int, cut_percent: Optional[int], unit: str) -> str:
    """Say what cut to offer, after a colon, or nothing when there is no cut percentage. The words ask for an offer, since an agent that reads a warning never cuts content on its own."""
    return "" if cut_percent is None else f": offer the architect a cut to at most {cut_size(cap, cut_percent)} {unit}, and change nothing before they approve its wording"


# CORE - CAPS ---------------------------------------------------------------- #


def cut_percent_in(limits: Any) -> Optional[int]:
    """Give the cut percentage that a limits object holds, or None when it holds no usable one."""
    percent = limits.get(CUT_PERCENT_KEY) if isinstance(limits, Mapping) else None
    return percent if is_headroom_percent(percent) else None


def cut_size(cap: int, cut_percent: int) -> int:
    """Give the size to cut a piece over its cap to: the cap less the cut percentage, rounded down, and never nothing for a cap of 1 or more."""
    return max(with_headroom(cap, cut_percent), min(cap, 1))


def soft_cap_warning(what: str, size: int, cap: Optional[int], cut_percent: Optional[int], unit: str = CHARACTERS) -> Optional[str]:
    """Give the warning for a size over a soft cap, or None when the size is at or below the cap, or there is no cap."""
    if not cap or size <= cap:
        return None
    return f"{_over_text(what, size, cap, 'soft cap', unit)}{_cut_text(cap, cut_percent, unit)}"


def hard_cap_warning(what: str, size: int, hard_cap: Optional[int], soft_cap: Optional[int], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a number of characters over the hard cap, or None when it is at or below the cap, or there is no cap. The size to cut to is the one of the soft cap, so that one cut settles both, or of the hard cap where there is no soft cap."""
    if not hard_cap or size <= hard_cap:
        return None
    lowest_cap = min(soft_cap or hard_cap, hard_cap)
    return f"{_over_text(what, size, hard_cap, 'hard cap', CHARACTERS)}, so the engine may not work as expected, because agents may cut off what is longer{_cut_text(lowest_cap, cut_percent, CHARACTERS)}"
