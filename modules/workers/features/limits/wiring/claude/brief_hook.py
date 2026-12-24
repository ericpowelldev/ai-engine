"""brief_hook.py: the hook script for Claude that gives the main agent a note when the brief of a worker that it has started lacks a part or is over its limit.

The hook's JSON arrives on standard input, after a call of a tool that starts a subagent. Only the worker of a tier is judged, by its name, and only when the main agent starts it. The note reaches the main agent beside the tool's result, and the worker runs on.

Usage: engine.py run --wired <wired folder> <module path> brief
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from ....tiers.wiring.claude.worker_names import is_tier_worker
from ...limit_checks import check_brief
from ...limit_rules import Verdict
from ...worker_reading import WorkerLaunch
from . import hook_answer

# HELPERS ---------------------------------------------------------------- #


def check_tier_brief(launch: WorkerLaunch, wired_folder: Path, module_key: str) -> Optional[Verdict]:
    """Judge the brief of the worker of a tier, and of no other subagent."""
    return check_brief(launch, wired_folder, module_key) if is_tier_worker(launch.worker_type) else None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the check of a brief on the hook's input for the session's wired folder and the script's entry. A missing wired folder or module folder passes."""
    wired_folder, module_key = hook_answer.script_place(os.environ)
    hook_answer.run_hook(hook_answer.worker_launch_of, lambda launch: check_tier_brief(launch, wired_folder, module_key), sys.stdin, sys.stdout)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
