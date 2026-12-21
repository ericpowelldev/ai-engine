"""Hand connector: hands to Claude's settings file the allow rules that let the agent run every script of every loaded module with no permission prompt."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path
from typing import List

from baseline.file_names import MODULE_FILE_NAME
from lib.files.files import read_json_object_or_problem
from lib.runs.runs import double_quoted_run_line, run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of this wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

SCRIPTS_FIELD = "scripts"

# The tools that the place rules name: `Edit` covers every tool that writes a file.
READ_TOOL = "Read"
EDIT_TOOL = "Edit"

# HELPERS ---------------------------------------------------------------- #


def declared_script_names(module_folder: str) -> List[str]:
    """Read the names of the scripts that a module's `module.json` declares, in its order. A file that cannot be read declares none: the baseline reports it."""
    data, _problem = read_json_object_or_problem(Path(module_folder) / MODULE_FILE_NAME)
    scripts = data.get(SCRIPTS_FIELD) if data else None
    return [name for name in scripts if isinstance(name, str)] if isinstance(scripts, dict) else []


def script_allow_rules(engine_root: str, wired_folder: str, module_folder: str, script_name: str) -> List[str]:
    """Build the allow rules of one script, alone and with any arguments, in the line that content states (the paths as a shell quotes them) and in the line with double quotes that an agent often types."""
    lines = (run_line(engine_root, wired_folder, module_folder, script_name), double_quoted_run_line(engine_root, wired_folder, module_folder, script_name))
    rules: List[str] = []
    for line in dict.fromkeys(lines):
        rules += [f"Bash({line})", f"Bash({line} *)"]
    return rules


def all_script_allow_rules(engine_root: str, wired_folder: str, module_folders: List[str]) -> List[str]:
    """Build the allow rules of every declared script of the given modules, without repeats."""
    rules: List[str] = []
    for module_folder in module_folders:
        for name in declared_script_names(module_folder):
            rules += script_allow_rules(engine_root, wired_folder, module_folder, name)
    return list(dict.fromkeys(rules))


def folder_rule(tool: str, folder: str) -> str:
    """Build the rule that allows a tool on everything under a folder, as the absolute path form `//<path>/**` that reaches outside the working folder."""
    return f"{tool}(//{str(folder).lstrip('/')}/**)"


def place_allow_rules(places, wired_folder: str, module_folders: List[str]) -> List[str]:
    """Build the rules for the places the engine owns: reading the engine's root, the wired folder, the profile folders, the state folder, the data folder of the modules, and each loaded module's folder, and writing in the data folder of the modules, where a procedure keeps the files of one run."""
    readable = [places.engine_root, wired_folder, places.profile_folder, places.project_profile_folder, places.state_folder, places.module_data_folder, *module_folders]
    rules = [folder_rule(READ_TOOL, folder) for folder in readable if folder]
    rules.append(folder_rule(EDIT_TOOL, places.module_data_folder))
    return list(dict.fromkeys(rules))


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_script_allow_rules(context) -> None:
    """Hand the settings entry with the allow rules of every declared script of every loaded module and of the engine's own places, for the run's wired folder."""
    wired_folder = str(context.writer.wired_folder)
    module_folders = [module.folder for module in context.modules]
    rules = all_script_allow_rules(context.places.engine_root, wired_folder, module_folders)
    rules += place_allow_rules(context.places, wired_folder, module_folders)
    if rules:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"permissions": {"allow": rules}}})
