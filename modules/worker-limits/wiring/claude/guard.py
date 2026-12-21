"""guard.py: the hook script for Claude that blocks a subagent from starting a subagent of its own.

The hook's JSON arrives on standard input, for a call of a tool that starts a subagent. A call that a subagent makes is blocked with exit code 2, and the main agent's call passes.

Usage: run.sh run --wired <wired folder> <entry name> guard
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys

import hook_answer
from limit_checks import check_guard

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the guard on the hook's input and exit with its code."""
    raise SystemExit(hook_answer.run_hook(check_guard, sys.stdin, sys.stdout, sys.stderr))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
