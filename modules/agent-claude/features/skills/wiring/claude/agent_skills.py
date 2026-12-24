"""agent_skills.py: list the skills that come with Claude Code or with the architect's account, each with its size, then the list for the option `skills.hidden`.

Usage: engine.py run [--profile <profile folder> --brand <brand>] <module path> agent-skills
The skills are those that the agent of the present session sees, else that of the profile's latest session with a list of skills, read from the transcripts in the profile's wired folder. The skills of the wired folder, of an installed plugin, of the session's project, and of the architect's own folder are left out.
The list holds the names that the profile hides already, then the others, the largest first. A skill that costs more when it is hidden is left out of the list and named.
It reads files and changes nothing. Exit codes: 0 when it ran, and 1 with a line on the error output when no session of the profile has a list of skills, or the profile cannot be read.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Set

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptProfile, ScriptSessionError, script_module_settings, script_profile
from baseline.features.launching.variables import PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.features.wired_folder.location import wired_folder_of
from lib.documents.frontmatter import split_document
from lib.options.settings_file import check_options
from lib.sessions.values import session_id_of

from ....addons.wiring.claude.plugin_install import installed_plugin_ids
from ....transcripts.wiring.claude.transcripts import SkillListing, read_skill_listing, session_transcripts
from .hidden_skills import HIDDEN_OPTION, OPTION_CHECKS, OPTION_GROUP
from .skill_files import NAME_KEY, SKILL_PATH

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "agent-skills"
# The brand is the name of this file's folder.
BRAND = Path(__file__).resolve().parent.name

# Hiding one of these costs more tokens than it saves. For `workflow-authoring`, a session without the skill in its list starts with more tokens than one with it.
COSTLIER_HIDDEN_SKILLS = ("workflow-authoring",)

# The folder of a project, or of the architect's home folder, that holds skills and command files as a configuration folder does.
OWN_FOLDER = ".claude"
COMMANDS_FOLDER = "commands"
COMMAND_SUFFIX = ".md"
# The manifest of a plugin that Claude Code brings from the account, below the wired folder. The list of installed plugins does not name such a plugin.
SYNCED_PLUGIN_PATH = "plugins/synced/*/*/.claude-plugin/plugin.json"
REPOSITORY_MARK = ".git"

SKILLS_TITLE = "Skills of Claude Code and of your account that the agent sees, by the size of their entries:"
LIST_TITLE = f"The list for the option {OPTION_GROUP}.{HIDDEN_OPTION}. Take out each skill that the agent should see:"
NONE_TEXT = "(none)"
NO_LISTING_TEXT = "no session of this profile has a list of skills yet: start a session of the profile, then run this again"

# HELPERS ---------------------------------------------------------------- #


def folder_skill_names(folder: Path) -> Set[str]:
    """Give the names that the skills and the command files of a configuration folder can have: a skill's folder and the `name` of its frontmatter, and a command file's path with a colon between its parts."""
    names: Set[str] = set()
    for file in folder.glob(SKILL_PATH.format(name="*")):
        stated = (split_document(file.read_text(encoding="utf-8", errors="replace"))[0] or {}).get(NAME_KEY)
        names.update({file.parent.name, stated} if isinstance(stated, str) else {file.parent.name})
    commands = folder / COMMANDS_FOLDER
    names.update(":".join(file.relative_to(commands).with_suffix("").parts) for file in commands.rglob(f"*{COMMAND_SUFFIX}"))
    return names


def project_folders(working_folder: Path) -> List[Path]:
    """Give the folders whose skills belong to the project of a working folder: the folder itself and each one above it, up to the repository's root."""
    folders: List[Path] = []
    for folder in (working_folder, *working_folder.parents):
        folders.append(folder)
        if (folder / REPOSITORY_MARK).exists():
            break
    return folders


def plugin_names(wired_folder: Path) -> Set[str]:
    """Give the names of the plugins of a wired folder: the installed ones and those that the account brings."""
    installed = {plugin.partition("@")[0] for plugin in installed_plugin_ids(wired_folder)}
    return installed | {manifest.parents[1].name for manifest in wired_folder.glob(SYNCED_PLUGIN_PATH)}


def is_plugin_skill(name: str, plugins: Iterable[str]) -> bool:
    """Tell whether a skill's name, `<plugin>:<skill>`, is that of one of the plugins."""
    plugin, colon, _skill = name.partition(":")
    return bool(colon) and plugin in plugins


# CORE - AGENT SKILLS ---------------------------------------------------------------- #


def latest_listing(wired_folder: Path, session_id: Optional[str]) -> Optional[SkillListing]:
    """Give the skills that the agent of the present session sees, else those of the latest session with a listing, or None when no session of the wired folder has one."""
    transcripts = sorted(session_transcripts(wired_folder), key=lambda path: path.stem != session_id)
    return next((listing for listing in map(read_skill_listing, transcripts) if listing.sizes), None)


def program_skill_sizes(listing: SkillListing, wired_folder: Path, home_folder: Path) -> Mapping[str, int]:
    """Give the size of each listed skill that comes with the agent's program or the account, without those of the wired folder, the home folder, the project, and the plugins."""
    places = [wired_folder, home_folder / OWN_FOLDER, *(folder / OWN_FOLDER for working in listing.folders for folder in project_folders(Path(working)))]
    own_names = {name for place in dict.fromkeys(places) for name in folder_skill_names(place)}
    plugins = plugin_names(wired_folder)
    return {name: size for name, size in listing.sizes.items() if name not in own_names and not is_plugin_skill(name, plugins)}


def hidden_already(profile: ScriptProfile, environ: Mapping[str, str], project_folder: Optional[str]) -> List[str]:
    """Give the names that the option `skills.hidden` states in the profile, or its default when it is no list of names."""
    module = script_module_settings(profile, environ, project_folder)
    options = module.settings.get(OPTION_GROUP)
    return check_options(options if isinstance(options, dict) else {}, OPTION_CHECKS, module.declaration.default_settings[OPTION_GROUP], OPTION_GROUP).values[HIDDEN_OPTION]


def render_skills(sizes: Mapping[str, int], hidden: Iterable[str]) -> str:
    """Render each skill with its size, the largest first, each skill that is better not hidden, and the list for the option in JSON."""
    by_size = sorted(sizes, key=lambda name: (-sizes[name], name))
    names = list(dict.fromkeys([*hidden, *by_size]))
    costlier = [f"Not in the list below: {name}, since hiding it costs more tokens than it saves." for name in names if name in COSTLIER_HIDDEN_SKILLS]
    listed = [name for name in names if name not in COSTLIER_HIDDEN_SKILLS]
    skills = [f"  {name}: {sizes[name]} characters" for name in by_size] or [f"  {NONE_TEXT}"]
    blocks = [[SKILLS_TITLE, *skills], costlier, [LIST_TITLE, json.dumps(listed, ensure_ascii=False)]]
    return "\n\n".join("\n".join(block) for block in blocks if block)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> int:
    """Print the skills and the list and give 0, or say what to do first and give 1."""
    project_folder = os.environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None
    try:
        profile = script_profile(os.environ)
        hidden = hidden_already(profile, os.environ, project_folder)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    wired_folder = wired_folder_of(Path(profile.profile_folder), BRAND, project_folder)
    listing = latest_listing(wired_folder, session_id_of(os.environ))
    if listing is None:
        say(SCRIPT_NAME, NO_LISTING_TEXT)
        return FAILURE_EXIT_CODE
    print(render_skills(program_skill_sizes(listing, wired_folder, Path(profile.home_folder)), hidden))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
