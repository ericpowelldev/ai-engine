"""Hand connector: hands to Claude's settings file the status line setting, which runs this module's script `status-line` on the parts file of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.files.python_file import load_python_file
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

STATUS_LINE_KEY = "statusLine"
STATUS_LINE_SCRIPT = "status-line"

PARTS_FILE_MODULE = Path(__file__).resolve().parents[2] / "utils" / "status" / "status_parts_file.py"

# HELPERS ---------------------------------------------------------------- #


def _parts_file_module():
    """Load the script folder's parts file module, which owns the path of the parts file."""
    return load_python_file(PARTS_FILE_MODULE, "session_status_line_parts_file")


def status_line_command(engine_root: str, wired_folder: str, module_folder: str, parts_file: str) -> str:
    """Build the line that runs the script `status-line` of the wired folder on the parts file through the entry script."""
    return run_line(engine_root, wired_folder, module_folder, STATUS_LINE_SCRIPT, [parts_file])


def status_line_settings(command: str) -> dict:
    """Build the settings entry of this module: the status line that runs the command."""
    return {STATUS_LINE_KEY: {"type": "command", "command": command}}


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_status_line(context) -> None:
    """Hand the status line setting, built from the session's places, the run's wired folder, and the module's key and folder."""
    wired_folder = context.writer.wired_folder
    parts_file = str(wired_folder / _parts_file_module().parts_file_path(context.module_key))
    command = status_line_command(context.places.engine_root, str(wired_folder), context.module_folder, parts_file)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": status_line_settings(command)})
