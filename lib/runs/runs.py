"""Building the text that starts a module's script through the engine's entry script, with the Python that builds it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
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


def python_word() -> str:
    """Give the word that starts Python in a line for a POSIX shell: `python3`, but on Windows, where that can be a placeholder of the Store, the path of the Python that runs this code."""
    return shlex.quote(sys.executable) if os.name == "nt" else "python3"


def entry_script_path(engine_root) -> str:
    """Give the path of the engine's entry script under the engine's root."""
    return str(Path(engine_root) / ENTRY_SCRIPT_FILE_NAME)


def start_words(engine_root, wired_folder) -> List[str]:
    """Give the words that open every start of a script for one wired folder: the Python that runs this code, the engine's entry script, and the run word with the wired folder."""
    return [sys.executable, entry_script_path(engine_root), RUN_WORD, WIRED_OPTION, str(wired_folder)]


def run_words(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> List[str]:
    """Give the words that start a script of the module in a folder, with no shell: the start words of the wired folder, the module's folder, the script's name, and the arguments."""
    return [*start_words(engine_root, wired_folder), str(module_folder), script_name, *(str(argument) for argument in arguments)]


def run_line_start(engine_root, wired_folder) -> str:
    """Build the text that opens every run line of one wired folder, each part quoted for a shell."""
    return shlex.join(start_words(engine_root, wired_folder))


def run_line(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> str:
    """Build the line that starts a script of the module in a folder with the Python that runs this code and the engine's entry script, each part quoted for a shell. The line states the wired folder, which sets the script's session (its profile and brand) whatever the session's variables say."""
    return shlex.join(run_words(engine_root, wired_folder, module_folder, script_name, arguments))


def event_run_line(engine_root, wired_folder, module_folder, script_name: str, arguments: Sequence[str] = ()) -> str:
    """Build the line of `run_line` for an event of the agent, which exits 0 without starting anything when the engine's entry script is gone, since Python's own exit code for a missing file is one that an agent can read as a block or a wake. More arguments can follow the line, and the script's exit code stays."""
    return f"[ ! -f {shlex.quote(entry_script_path(engine_root))} ] || {run_line(engine_root, wired_folder, module_folder, script_name, arguments)}"
