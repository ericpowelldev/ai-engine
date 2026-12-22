"""limits_hook.py: the hook script for Claude that stops a subagent at the turn limit of its tier before a call of a tool, and after a call gives it a note once per step as its context passes the soft token limit.

The hook's JSON arrives on standard input. A subagent's model calls and latest context are read from its transcript through the reader that the settings file of the script's entry in the wired folder names. At the turn limit the call is denied, with a note to report now. After a call, a failed one included, a step of the soft token limit reaches the subagent beside the tool's result.

Usage: engine.py run --wired <wired folder> <module path> limits
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

from baseline.features.entry.script_session import ScriptSessionError, script_module_key
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE

from ....tiers.wiring.claude.worker_names import tier_worker_name
from ...limit_checks import check_limits
from ...worker_reading import WorkerCall
from . import hook_answer

# HELPERS ---------------------------------------------------------------- #


def with_tier_name(call: WorkerCall, wired_folder: Path) -> WorkerCall:
    """Give the call with its worker named by its tier, where the wired folder has a definition that says so."""
    return replace(call, worker_type=tier_worker_name(call.worker_type, wired_folder))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the limits on the hook's input for the session's wired folder and the script's entry. A missing wired folder or module folder passes."""
    wired_text = os.environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_text:
        raise SystemExit(0)
    try:
        module_key = script_module_key(os.environ)
    except ScriptSessionError:
        raise SystemExit(0)
    wired_folder = Path(wired_text)
    hook_answer.run_hook(lambda call: check_limits(with_tier_name(call, wired_folder), wired_folder, module_key), sys.stdin, sys.stdout)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
