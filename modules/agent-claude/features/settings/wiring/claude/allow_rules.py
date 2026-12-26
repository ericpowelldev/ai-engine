"""Write connector of the allow rules: hands to Claude's settings file the rule that lets the agent start the scripts of the loaded modules, and the rules that let it read the engine's own places, with no permission prompt."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any, List, Sequence, Set, Tuple

from lib.runs.runs import run_line_start

from .permission_paths import PERMISSIONS_KEY, permission_path
from .settings_documents import enforced_settings
from .settings_file import SETTINGS_HANDOFF, SETTINGS_KEY

# TYPES ---------------------------------------------------------------- #

Place = Tuple[str, Tuple[str, ...]]
"""A tool and the path parts of a folder that it is allowed on."""

# CONSTANTS ---------------------------------------------------------------- #

# The tools that the place rules name: `Edit` covers every tool that writes a file.
READ_TOOL = "Read"
EDIT_TOOL = "Edit"

# A rule that allows a tool on everything under one absolute folder, with no other pattern in the path.
PLACE_RULE_PATTERN = re.compile(r"(\w+)\(//([^*]+)/\*\*\)")

# HELPERS ---------------------------------------------------------------- #


def folder_parts(folder) -> Tuple[str, ...]:
    """Give the path parts of an absolute folder, so that folders compare by whole parts."""
    return PurePosixPath("/", permission_path(str(folder)).lstrip("/")).parts


def folder_rule(tool: str, folder: str) -> str:
    """Build the rule that allows a tool on everything under a folder, as the absolute path form `//<path>/**` that reaches outside the working folder."""
    return f"{tool}(//{permission_path(str(folder)).lstrip('/')}/**)"


def document_places(document_settings: Sequence[Any]) -> Set[Place]:
    """Give the tool and folder of each allow rule of the settings that has the plain form of a place rule."""
    places: Set[Place] = set()
    for settings in document_settings:
        permissions = settings.get(PERMISSIONS_KEY) if isinstance(settings, dict) else None
        allowed = permissions.get("allow") if isinstance(permissions, dict) else None
        for rule in allowed if isinstance(allowed, list) else []:
            found = PLACE_RULE_PATTERN.fullmatch(rule) if isinstance(rule, str) else None
            if found:
                places.add((found.group(1), folder_parts(found.group(2))))
    return places


def is_covered(place: Place, generated: Sequence[Place], documented: Set[Place]) -> bool:
    """Tell whether another rule of the same tool allows a place: a documented one for its folder or a parent, or a generated one for a parent."""
    tool, parts = place
    parents = [(tool, parts[:length]) for length in range(1, len(parts))]
    return place in documented or any(parent in documented or parent in generated for parent in parents)


# CORE - ALLOW RULES ---------------------------------------------------------------- #


def script_allow_rule(context) -> str:
    """Build the one rule that allows every run line of the wired folder."""
    return f"Bash({run_line_start(context.places.engine_root, context.writer.wired_folder)} *)"


def place_allow_rules(context, document_settings: Sequence[Any] = ()) -> List[str]:
    """Build the rules for the engine's own places: reading each of them and each loaded module's folder, and writing only in the folder of all module data, where a skill keeps the files of one run. A place that another of these rules or a rule of the settings documents covers gets none."""
    places = context.places
    readable = [places.engine_root, context.writer.wired_folder, places.profile_folder, places.project_profile_folder, places.sessions_folder, places.module_data_folder, *(module.folder for module in context.modules)]
    wanted = [*((READ_TOOL, folder) for folder in readable if folder), (EDIT_TOOL, places.module_data_folder)]
    folders = {(tool, folder_parts(folder)): str(folder) for tool, folder in wanted}
    documented = document_places(document_settings)
    return [folder_rule(place[0], folder) for place, folder in folders.items() if not is_covered(place, list(folders), documented)]


def hand_allow_rules(context) -> None:
    """Hand one settings entry with every allow rule."""
    rules = [script_allow_rule(context), *place_allow_rules(context, enforced_settings(context))]
    context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {PERMISSIONS_KEY: {"allow": rules}}})
