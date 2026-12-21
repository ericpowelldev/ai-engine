"""Building the text that starts a module's script through the engine's entry script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shlex
from pathlib import Path
from typing import Sequence

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_SCRIPT_PARTS = ("baseline", "scripts", "run.sh")
RUN_WORD = "run"
WIRED_OPTION = "--wired"
BRAND_OPTION = "--brand"
PROFILE_OPTION = "--profile"
PROJECT_PROFILE_OPTION = "--project-profile"

# CORE - RUN LINE ---------------------------------------------------------------- #


def entry_script_path(engine_root) -> str:
    """Give the path of the engine's entry script under the engine's root."""
    return str(Path(engine_root).joinpath(*ENTRY_SCRIPT_PARTS))


def run_line(engine_root, wired_folder, module_entry_name: str, script_name: str, arguments: Sequence[str] = ()) -> str:
    """Build the line that starts a script of a module through the entry script, with each part quoted for a shell. The line states the wired folder, which sets the script's session (its module, profile, and brand) whatever the session's variables say."""
    parts = [entry_script_path(engine_root), RUN_WORD, WIRED_OPTION, str(wired_folder), module_entry_name, script_name, *(str(argument) for argument in arguments)]
    return " ".join(shlex.quote(part) for part in parts)


def double_quoted_run_line(engine_root, wired_folder, module_entry_name: str, script_name: str) -> str:
    """Build the line of `run_line` with no arguments, with the entry script's path and the wired folder in double quotes, as an agent often types it."""
    return f'"{entry_script_path(engine_root)}" {RUN_WORD} {WIRED_OPTION} "{wired_folder}" {module_entry_name} {script_name}'
