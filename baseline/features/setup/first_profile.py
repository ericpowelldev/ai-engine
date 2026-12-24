"""The profiles that setup works on: those of the process folder, or a first one made in a folder that has none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import List

from baseline.features.creating.process_folder import create_process_folder, find_profile_folders
from baseline.features.creating.profile import create_profile
from baseline.features.issues.issues import Issues
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.setup.setup_run import SetupRun, SetupStopped
from baseline.file_names import PROFILES_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME
from lib.names.names import is_valid_path_name, same_folder

# CONSTANTS ---------------------------------------------------------------- #

NAME_FORM = "lowercase letters and digits joined by single hyphens"

# HELPERS ---------------------------------------------------------------- #


def _has_name(run: SetupRun, folder: str, name: str) -> bool:
    """Tell whether the profile of a folder has a name."""
    profile = read_named_profile(folder, Issues(), engine_root=str(run.engine_root), home_folder=str(run.machine.home), environ=run.environ)
    return profile is not None and profile.name == name


def _first_name(run: SetupRun, name: str) -> str:
    """Give the name of the first profile: the one given, or the person's answer."""
    if name and not is_valid_path_name(name):
        raise SetupStopped(f"the name {name!r} must be {NAME_FORM}")
    if not name and not run.questions.interactive:
        raise SetupStopped(f"{run.process_folder} holds no profile yet: run it again with --name <name>, which makes the first one")
    if not name:
        print(f"{run.process_folder} holds no profile yet. A profile is one way that you work with an agent, such as for your job, and its name is part of the command that starts it.")
    while not is_valid_path_name(name):
        name = run.questions.ask_text(f"Name of your first profile ({NAME_FORM}): ")
    return name


def _create_first_profile(run: SetupRun, name: str) -> str:
    """Make what the process folder lacks and a first profile in it, and give the profile's folder."""
    folder = os.path.join(run.process_folder, PROFILES_FOLDER_NAME, name)
    try:
        create_process_folder(Path(run.process_folder), run.engine_root)
    except OSError as error:
        raise SetupStopped(f"the process folder cannot be made: {error}") from error
    problems = create_profile(folder, engine_root=run.engine_root, machine=run.machine, environ=run.environ, name=name).problems
    if problems:
        raise SetupStopped("; ".join(problems))
    print(f"Created the profile {name} in {folder}")
    return folder


# CORE - PROFILES ---------------------------------------------------------------- #


def profile_folders_of_run(run: SetupRun, name: str) -> List[str]:
    """Give the folder of each profile of the process folder, those of projects left out, or of a first one that is made now. A name that none of the profiles has stops the run."""
    if same_folder(run.process_folder, run.engine_root):
        raise SetupStopped(f"{run.process_folder} is the engine's own folder: give the folder of your profiles, which is another one")
    found = find_profile_folders(run.process_folder, run.engine_root)
    folders = [folder for folder in found if os.path.basename(folder) != PROJECT_PROFILE_FOLDER_NAME]
    if not folders:
        return [_create_first_profile(run, _first_name(run, name))]
    if name and not any(_has_name(run, folder, name) for folder in folders):
        raise SetupStopped(f"--name only names the first profile, and {run.process_folder} has profiles: `engine.py create-profile --folder <folder> --name {name}` makes another one")
    return folders
