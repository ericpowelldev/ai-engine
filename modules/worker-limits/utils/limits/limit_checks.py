"""limit_checks.py: each limit's check of one call of a tool, as a brand's hook script runs it: the guard, the soft token limit, and the turn limit, each giving a verdict or none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from lib.files.python_file import load_python_file

limit_rules = load_python_file(Path(__file__).resolve().parent / "limit_rules.py", once=True)
GUARD_TEXT = limit_rules.GUARD_TEXT
Verdict = limit_rules.Verdict
tier_of_worker = limit_rules.tier_of_worker
token_verdict = limit_rules.token_verdict
turn_verdict = limit_rules.turn_verdict
limit_settings = load_python_file(Path(__file__).resolve().parent / "limit_settings.py", once=True)
TIER_LIMITS_OPTION = limit_settings.TIER_LIMITS_OPTION
read_limit_settings = limit_settings.read_limit_settings
worker_reading = load_python_file(Path(__file__).resolve().parent / "worker_reading.py", once=True)
WorkerCall = worker_reading.WorkerCall
marker_path = worker_reading.marker_path
read_noted_step = worker_reading.read_noted_step
worker_calls = worker_reading.worker_calls
write_noted_step = worker_reading.write_noted_step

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
