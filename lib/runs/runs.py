"""Building the text that starts a module's script through the engine's entry script, with the Python that builds it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shlex
import sys
from pathlib import Path
from typing import List, Sequence

# CONSTANTS ---------------------------------------------------------------- #

# The engine's entry script, at the engine's root.
ENTRY_SCRIPT_FILE_NAME = "engine.py"
RUN_WORD = "run"
WIRED_OPTION = "--wired"
BRAND_OPTION = "--brand"
PROFILE_OPTION = "--profile"
PROJECT_PROFILE_OPTION = "--project-profile"

# CORE - RUN LINE ---------------------------------------------------------------- #


def entry_script_path(engine_root) -> str:
    """Give the path of the engine's entry script under the engine's root."""
    return str(Path(engine_root) / ENTRY_SCRIPT_FILE_NAME)


def run_words(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> List[str]:
    """Give the words that start a script of the module in a folder, with no shell: the Python that runs this code, the engine's entry script, and the run word with the wired folder, the module's folder, the script's name, and the arguments."""
    return [sys.executable, entry_script_path(engine_root), RUN_WORD, WIRED_OPTION, str(wired_folder), str(module_folder), script_name, *(str(argument) for argument in arguments)]


def run_line(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> str:
    """Build the line that starts a script of the module in a folder with the Python that runs this code and the engine's entry script, each part quoted for a shell. The line states the wired folder, which sets the script's session (its profile and brand) whatever the session's variables say."""
    return " ".join(shlex.quote(word) for word in run_words(engine_root, wired_folder, module_folder, script_name, arguments))


def event_run_line(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> str:
    """Build the line of `run_line` for an event of the agent, which exits 0 without starting anything when the engine's entry script is gone, since Python's own exit code for a missing file is one that an agent can read as a block or a wake. More arguments can follow the line, and the script's exit code stays."""
    return f"[ ! -f {shlex.quote(entry_script_path(engine_root))} ] || {run_line(engine_root, wired_folder, module_folder, script_name, arguments)}"


def double_quoted_run_line(engine_root, wired_folder, module_folder, script_name: str) -> str:
    """Build the line of `run_line` with no arguments, with the Python's path, the entry script's path, the wired folder, and the module's folder in double quotes, as an agent often types it."""
    return f'"{sys.executable}" "{entry_script_path(engine_root)}" {RUN_WORD} {WIRED_OPTION} "{wired_folder}" "{module_folder}" {script_name}'
