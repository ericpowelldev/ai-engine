"""limit_checks.py: each limit's check of one call of a tool, as the brand's scripts run them: the guard, the brief of a launched worker, and the turn limit before a call with the soft token limit after it, each giving a verdict or none, the last two with the limits less their headroom."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from lib.options.headroom import with_headroom

from .limit_rules import GUARD_TEXT, Verdict, brief_verdict, tier_of_worker, token_verdict, turn_verdict
from .limit_settings import HEADROOM_PERCENT, SOFT_TOKENS, TIERS, TURNS, read_brief_limit, read_limit_settings
from .worker_reading import WorkerCall, WorkerLaunch, find_marker, make_marker, read_noted_step, worker_calls, write_noted_step

# CONSTANTS ---------------------------------------------------------------- #

# The limits that keep the headroom. The step of the soft token limit is a distance between notes, not a limit.
HEADROOM_LIMITS = (SOFT_TOKENS, TURNS)

# HELPERS ---------------------------------------------------------------- #


def limits_with_headroom(limits: Mapping[str, int], percent: int) -> Dict[str, int]:
    """Give a tier's limits with the soft token limit and the turn limit less the headroom. A limit above zero stays at least 1, and a limit of zero stays zero, so it still means none."""
    lowered = dict(limits)
    for name in HEADROOM_LIMITS:
        if limits[name] > 0:
            lowered[name] = max(1, with_headroom(limits[name], percent))
    return lowered


def worker_limits(settings: Mapping, call: WorkerCall) -> Dict[str, int]:
    """Give the limits of the worker's tier from the settings file, less the headroom."""
    return limits_with_headroom(settings[TIERS][tier_of_worker(call.worker_type)], settings[HEADROOM_PERCENT])


# CORE - CHECKS ---------------------------------------------------------------- #


def check_guard(call: WorkerCall) -> Optional[Verdict]:
    """Block a call that starts a worker when a worker makes it."""
    return Verdict(GUARD_TEXT, block=True) if call.worker_id else None


def check_brief(launch: WorkerLaunch, wired_folder: Path, module_key: str) -> Optional[Verdict]:
    """Note what is wrong with the brief of a worker that the main agent starts. A launch by a worker is not judged."""
    if launch.launcher_id:
        return None
    limit = read_brief_limit(wired_folder, module_key)
    return brief_verdict(launch.worker_type, launch.brief, limit) if limit is not None else None


def soft_token_note(settings: Mapping, call: WorkerCall, calls: List[Any], limits: Mapping[str, int]) -> Optional[Verdict]:
    """Note the newest step of the soft token limit that the worker's latest context has passed, once per step, keeping the step noted."""
    if not calls:
        return None
    noted = read_noted_step(find_marker(settings, call))
    verdict, step = token_verdict(calls[-1].context, limits, noted)
    marker = make_marker(settings, call) if step > noted else None
    if marker is not None:
        write_noted_step(marker, step)
    return verdict


def check_limits(call: WorkerCall, wired_folder: Path, module_key: str) -> Optional[Verdict]:
    """Before a call, block it once the worker's model calls have reached its tier's turn limit. After a call, note a newly passed step of the tier's soft token limit. Both limits are less their headroom."""
    settings = read_limit_settings(wired_folder, module_key)
    calls = worker_calls(settings, call) if settings is not None else None
    if calls is None:
        return None
    limits = worker_limits(settings, call)
    return soft_token_note(settings, call, calls, limits) if call.finished else turn_verdict(len(calls), limits)
