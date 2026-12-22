"""Write connector of the allow rules: hands to Claude's settings file the rules that let the agent start the scripts of the loaded modules, and read the engine's own places, with no permission prompt."""

# IMPORTS ---------------------------------------------------------------- #

import os
from pathlib import Path
from typing import Any, Iterator, List, Sequence

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME, off_feature_of
from baseline.features.wiring.wiring_load import features_on
from baseline.file_names import BASELINE_FOLDER_NAME
from lib.documents.item import SCRIPTS_FOLDER
from lib.names.names import same_folder
from lib.runs.runs import double_quoted_run_line, run_line

from .settings_documents import enforced_settings
from .settings_file import SETTINGS_HANDOFF, SETTINGS_KEY

# CONSTANTS ---------------------------------------------------------------- #

# The tools that the place rules name: `Edit` covers every tool that writes a file.
READ_TOOL = "Read"
EDIT_TOOL = "Edit"

# HELPERS ---------------------------------------------------------------- #


def scripts_under(folder: Path, module_folder: str) -> List[str]:
    """Name each Python file in the `scripts/` folder of an item or a feature as a start line does, by its path in the module."""
    return [Path(os.path.relpath(path, module_folder)).as_posix() for path in sorted((folder / SCRIPTS_FOLDER).rglob("*.py"))]


def named_scripts(module) -> List[str]:
    """Name the scripts that a `module.json` names, without those in the folder of a feature that is off."""
    return [name for name, path in module.scripts.items() if off_feature_of(path, module.features) is None]


def feature_scripts(module) -> List[str]:
    """Name the scripts of a module's features that are on, without those that its `module.json` names, which start by that name."""
    named = {Path(path) for path in module.scripts.values()}
    found = [script for feature in features_on(module) for script in scripts_under(Path(module.folder, FEATURES_FOLDER_NAME, feature), module.folder)]
    return [script for script in found if Path(script) not in named]


def texts_in(value: Any) -> Iterator[str]:
    """Give each text of a settings value, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for item in value.values() if isinstance(value, dict) else value:
            yield from texts_in(item)


def script_rules(start_lines: List[str]) -> List[str]:
    """Build the allow rules of one script from its start lines, each alone and with any arguments."""
    return [rule for line in dict.fromkeys(start_lines) for rule in (f"Bash({line})", f"Bash({line} *)")]


def folder_rule(tool: str, folder: str) -> str:
    """Build the rule that allows a tool on everything under a folder, as the absolute path form `//<path>/**` that reaches outside the working folder."""
    return f"{tool}(//{str(folder).lstrip('/')}/**)"


# CORE - ALLOW RULES ---------------------------------------------------------------- #


def script_allow_rules(context, document_settings: Sequence[Any] = ()) -> List[str]:
    """Build the rules of each script that a `module.json` names, that a skill brings, or that a feature holds, but none of a feature that is off. A feature's script whose start line a settings entry or a settings document holds, such as a hook's, is started by Claude Code and gets none, and neither do the baseline's, which the words of the entry script start."""
    engine_root, wired_folder = context.places.engine_root, context.writer.wired_folder
    settings_texts = list(texts_in([context.handoffs.get(SETTINGS_HANDOFF), *document_settings]))
    rules: List[str] = []
    for module in context.modules:
        if same_folder(module.folder, Path(engine_root, BASELINE_FOLDER_NAME)):
            continue
        skill_folders = [skill.folder for skill in context.texts.skills.values() if skill.module == module.key and skill.folder]
        scripts = [*named_scripts(module), *(script for folder in skill_folders for script in scripts_under(Path(folder), module.folder))]
        for script in feature_scripts(module):
            line = run_line(engine_root, wired_folder, module.folder, script)
            if not any(line in text for text in settings_texts):
                scripts.append(script)
        for script in scripts:
            rules += script_rules([build(engine_root, wired_folder, module.folder, script) for build in (run_line, double_quoted_run_line)])
    return rules


def place_allow_rules(context) -> List[str]:
    """Build the rules for the engine's own places: reading each of them and each loaded module's folder, and writing only in the data folder of the modules, where a skill keeps the files of one run."""
    places = context.places
    readable = [places.engine_root, context.writer.wired_folder, places.profile_folder, places.project_profile_folder, places.state_folder, places.module_data_folder, *(module.folder for module in context.modules)]
    return [*(folder_rule(READ_TOOL, folder) for folder in readable if folder), folder_rule(EDIT_TOOL, places.module_data_folder)]


def hand_allow_rules(context) -> None:
    """Hand one settings entry with every allow rule, each once."""
    rules = list(dict.fromkeys(script_allow_rules(context, enforced_settings(context)) + place_allow_rules(context)))
    context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {"permissions": {"allow": rules}}})
