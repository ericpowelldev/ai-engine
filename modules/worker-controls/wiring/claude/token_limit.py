"""token_limit.py: the hook script for Claude that gives a subagent a note once per step as its context passes the soft token limit of its tier.

The hook's JSON arrives on standard input, after a tool call. A subagent's latest context is read from its transcript through the reader that the settings file of the script's entry in the wired folder names. A note reaches the subagent beside the tool's result, and the script always exits 0.

Usage: engine.py run --wired <wired folder> <module path> token-limit
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import ScriptSessionError, script_module_key
from lib.files.python_file import load_python_file

hook_answer = load_python_file(Path(__file__).resolve().parent / "hook_answer.py", once=True)
limit_checks = load_python_file(hook_answer.LIMITS_FOLDER / "limit_checks.py", once=True)
check_soft_token_limit = limit_checks.check_soft_token_limit

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Run the soft token limit on the hook's input for the session's wired folder and the script's entry, and exit with its code. A missing wired folder or module folder passes."""
    wired_text = os.environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_text:
        raise SystemExit(0)
    try:
        module_key = script_module_key(os.environ)
    except ScriptSessionError:
        raise SystemExit(0)
    wired_folder = Path(wired_text)
    raise SystemExit(hook_answer.run_hook(lambda call: check_soft_token_limit(call, wired_folder, module_key), sys.stdin, sys.stdout, sys.stderr))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
