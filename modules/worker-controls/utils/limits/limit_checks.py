"""limit_checks.py: each limit's check of one call of a tool, as the brand's script for that event runs it: the guard, the soft token limit, and the turn limit, each giving a verdict or none, with the limits less their headroom."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, Mapping, Optional

from lib.files.python_file import load_python_file
from lib.options.headroom import with_headroom

limit_rules = load_python_file(Path(__file__).resolve().parent / "limit_rules.py", once=True)
GUARD_TEXT = limit_rules.GUARD_TEXT
Verdict = limit_rules.Verdict
tier_of_worker = limit_rules.tier_of_worker
token_verdict = limit_rules.token_verdict
turn_verdict = limit_rules.turn_verdict
limit_settings = load_python_file(Path(__file__).resolve().parent / "limit_settings.py", once=True)
HEADROOM_PERCENT_OPTION = limit_settings.HEADROOM_PERCENT_OPTION
SOFT_TOKEN_LIMIT = limit_settings.SOFT_TOKEN_LIMIT
TIER_LIMITS_OPTION = limit_settings.TIER_LIMITS_OPTION
TURN_LIMIT = limit_settings.TURN_LIMIT
read_limit_settings = limit_settings.read_limit_settings
worker_reading = load_python_file(Path(__file__).resolve().parent / "worker_reading.py", once=True)
WorkerCall = worker_reading.WorkerCall
marker_path = worker_reading.marker_path
read_noted_step = worker_reading.read_noted_step
worker_calls = worker_reading.worker_calls
write_noted_step = worker_reading.write_noted_step

# CONSTANTS ---------------------------------------------------------------- #

# The limits that keep the headroom. The step of the soft token limit is a distance between notes, not a limit.
HEADROOM_LIMITS = (SOFT_TOKEN_LIMIT, TURN_LIMIT)

# HELPERS ---------------------------------------------------------------- #


def limits_with_headroom(limits: Mapping[str, int], percent: int) -> Dict[str, int]:
    """Give a tier's limits with the soft token limit and the turn limit less the headroom. A limit above zero stays at least 1, and a limit of zero stays zero, so a turn limit of zero still means none."""
    lowered = dict(limits)
    for name in HEADROOM_LIMITS:
        if limits[name] > 0:
            lowered[name] = max(1, with_headroom(limits[name], percent))
    return lowered


def worker_limits(settings: Mapping, call: WorkerCall) -> Dict[str, int]:
    """Give the limits of the worker's tier from the settings file, less the headroom."""
    return limits_with_headroom(settings[TIER_LIMITS_OPTION][tier_of_worker(call.worker_type)], settings[HEADROOM_PERCENT_OPTION])

# CORE - CHECKS ---------------------------------------------------------------- #


def check_guard(call: WorkerCall) -> Optional[Verdict]:
    """Block a call that starts a worker when a worker makes it."""
    return Verdict(GUARD_TEXT, block=True) if call.worker_id else None


def check_soft_token_limit(call: WorkerCall, wired_folder: Path, module_key: str) -> Optional[Verdict]:
    """Note the newest step of the soft token limit, less its headroom, that the worker's latest context has passed, once per step, keeping the step noted."""
    settings = read_limit_settings(wired_folder, module_key)
    calls = worker_calls(settings, call) if settings is not None else None
    marker = marker_path(settings, call) if calls else None
    if marker is None:
        return None
    limits = worker_limits(settings, call)
    noted = read_noted_step(marker)
    verdict, step = token_verdict(calls[-1].context, limits, noted)
    if step > noted:
        write_noted_step(marker, step)
    return verdict


def check_turn_limit(call: WorkerCall, wired_folder: Path, module_key: str) -> Optional[Verdict]:
    """Block a worker's call once its model calls have reached its tier's turn limit less its headroom."""
    settings = read_limit_settings(wired_folder, module_key)
    calls = worker_calls(settings, call) if settings is not None else None
    if calls is None:
        return None
    return turn_verdict(len(calls), worker_limits(settings, call))
