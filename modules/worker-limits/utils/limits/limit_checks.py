"""limit_checks.py: each limit's check of one call of a tool, as a brand's hook script runs it: the guard, the soft token limit, and the turn limit, each giving a verdict or none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from limit_rules import GUARD_TEXT, Verdict, tier_of_worker, token_verdict, turn_verdict
from limit_settings import TIER_LIMITS_OPTION, read_limit_settings
from worker_reading import WorkerCall, marker_path, read_noted_step, worker_calls, write_noted_step

# CORE - CHECKS ---------------------------------------------------------------- #


def check_guard(call: WorkerCall) -> Optional[Verdict]:
    """Block a call that starts a worker when a worker makes it."""
    return Verdict(GUARD_TEXT, block=True) if call.worker_id else None


def check_soft_token_limit(call: WorkerCall, wired_folder: Path, entry_name: str) -> Optional[Verdict]:
    """Note the newest step of the soft token limit that the worker's latest context has passed, once per step, keeping the step noted."""
    settings = read_limit_settings(wired_folder, entry_name)
    calls = worker_calls(settings, call) if settings is not None else None
    marker = marker_path(settings, call) if calls else None
    if marker is None:
        return None
    limits = settings[TIER_LIMITS_OPTION][tier_of_worker(call.worker_type)]
    noted = read_noted_step(marker)
    verdict, step = token_verdict(calls[-1].context, limits, noted)
    if step > noted:
        write_noted_step(marker, step)
    return verdict


def check_turn_limit(call: WorkerCall, wired_folder: Path, entry_name: str) -> Optional[Verdict]:
    """Block a worker's call once its model calls have reached its tier's turn limit."""
    settings = read_limit_settings(wired_folder, entry_name)
    calls = worker_calls(settings, call) if settings is not None else None
    if calls is None:
        return None
    return turn_verdict(len(calls), settings[TIER_LIMITS_OPTION][tier_of_worker(call.worker_type)])
