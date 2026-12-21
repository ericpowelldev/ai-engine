"""token_limit.py: the hook script for Claude that gives a subagent a note once per step as its context passes the soft token limit of its tier.

The hook's JSON arrives on standard input, after a tool call. A subagent's latest context is read from its transcript through the reader that the settings file of the script's entry in the wired folder names. A note reaches the subagent beside the tool's result, and the script always exits 0.

Usage: run.sh run --wired <wired folder> <entry name> token-limit <wired folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path

from baseline.scripts.script_session import ScriptSessionError, script_entry_name
from lib.files.python_file import load_python_file

hook_answer = load_python_file(Path(__file__).resolve().parent / "hook_answer.py", once=True)
limit_checks = load_python_file(hook_answer.LIMITS_FOLDER / "limit_checks.py", once=True)
check_soft_token_limit = limit_checks.check_soft_token_limit

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the soft token limit on the hook's input for the wired folder given and the script's entry, and exit with its code. A missing wired folder or entry name passes."""
    if len(sys.argv) != 2:
        raise SystemExit(0)
    try:
        entry_name = script_entry_name(os.environ)
    except ScriptSessionError:
        raise SystemExit(0)
    wired_folder = Path(sys.argv[1])
    raise SystemExit(hook_answer.run_hook(lambda call: check_soft_token_limit(call, wired_folder, entry_name), sys.stdin, sys.stdout, sys.stderr))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
