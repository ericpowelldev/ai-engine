"""guard.py: the hook script for Claude that blocks a subagent from starting a subagent of its own.

The hook's JSON arrives on standard input, for a call of a tool that starts a subagent. A call that a subagent makes is blocked with exit code 2, and the main agent's call passes.

Usage: engine.py run --wired <wired folder> <module path> guard
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path

from lib.files.python_file import load_python_file

hook_answer = load_python_file(Path(__file__).resolve().parent / "hook_answer.py", once=True)
limit_checks = load_python_file(hook_answer.LIMITS_FOLDER / "limit_checks.py", once=True)
check_guard = limit_checks.check_guard

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the guard on the hook's input and exit with its code."""
    raise SystemExit(hook_answer.run_hook(check_guard, sys.stdin, sys.stdout, sys.stderr))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
