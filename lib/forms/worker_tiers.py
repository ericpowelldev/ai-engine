"""The names of the worker tiers, from the smallest to the largest."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional

# CONSTANTS ---------------------------------------------------------------- #

WORKER_TIERS = ("xs", "sm", "md", "lg", "xl")

# CORE - WORKER TIERS ---------------------------------------------------------------- #


def is_worker_tier(name: Any) -> bool:
    """Tell whether a name is the name of a worker tier."""
    return isinstance(name, str) and name in WORKER_TIERS


def worker_tier_problem(name: Any) -> Optional[str]:
    """Return what is wrong with the name of a worker tier, or None."""
    return None if is_worker_tier(name) else f"{name!r} is not a worker tier, which is one of {', '.join(WORKER_TIERS)}"
