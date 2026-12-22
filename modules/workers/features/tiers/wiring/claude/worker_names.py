"""The names that Claude knows the worker of each tier and the explorer by."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from ..shared.tier_guidance import EXPLORER_TIER

# CONSTANTS ---------------------------------------------------------------- #

WORKER_NAME = "worker-{tier}"
# The explorer replaces the one that Claude has built in, so it takes that one's name.
EXPLORER_NAME = "Explore"
EXPLORER_FILE = "agents/explore.md"

# CORE - WORKER NAMES ---------------------------------------------------------------- #


def tier_worker_name(agent_type: str, wired_folder: Path) -> str:
    """Give the name of a tier's worker for a subagent's type: the explorer that the wired folder defines is the worker of its tier. Any other type, and the explorer that Claude has built in, stays as it is."""
    return WORKER_NAME.format(tier=EXPLORER_TIER) if agent_type == EXPLORER_NAME and (wired_folder / EXPLORER_FILE).is_file() else agent_type
