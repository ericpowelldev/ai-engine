"""guard.py: the hook script for Claude that blocks a subagent from starting a subagent of its own.

The hook's JSON arrives on standard input, for a call of a tool that starts a subagent. A call that a subagent makes is denied in the JSON that it prints, and the main agent's call passes.

Usage: engine.py run --wired <wired folder> <module path> guard
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys

from ...limit_checks import check_guard
from . import hook_answer

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the guard on the hook's input."""
    hook_answer.run_hook(hook_answer.worker_call_of, check_guard, sys.stdin, sys.stdout)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
