"""The profiles that setup works on: those of the process folder that the machine uses, or a first one made in a folder that has none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Sequence

from baseline.features.creating.process_folder import create_process_folder, find_profile_folders
from baseline.features.creating.profile import create_profile
from baseline.features.issues.issues import Issues
from baseline.features.machines.machine_files import PROFILES_USED_FIELD, MachineFile
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.setup.setup_run import SetupRun, SetupStopped
from baseline.file_names import PROFILES_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME
from lib.names.names import is_valid_path_name, same_folder

# CONSTANTS ---------------------------------------------------------------- #

NAME_FORM = "lowercase letters and digits joined by single hyphens"

# HELPERS ---------------------------------------------------------------- #


def _name_of(run: SetupRun, folder: str) -> Optional[str]:
    """Give the name of the profile of a folder, or None when it cannot be read."""
    profile = read_named_profile(folder, Issues(), engine_root=str(run.engine_root), home_folder=str(run.machine.home), environ=run.environ)
    return profile.name if profile is not None else None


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
    if name and name not in [_name_of(run, folder) for folder in folders]:
        raise SetupStopped(f"--name only names the first profile, and {run.process_folder} has profiles: `engine.py create-profile --folder <folder> --name {name}` makes another one")
    return folders


def used_profile_folders(run: SetupRun, folders: Sequence[str], machine_file: MachineFile) -> List[str]:
    """Give the folders of the profiles that the machine uses, which are all when its file does not limit them, and note each name that no profile has. A profile that cannot be read stays, so that its problem is reported."""
    used = machine_file.profiles_used
    if used is None:
        return list(folders)
    names = {folder: _name_of(run, folder) for folder in folders}
    for name in used:
        if name not in names.values():
            run.leave(f"Correct `{PROFILES_USED_FIELD}` in {machine_file.path}: no profile has the name {name}")
    return [folder for folder, name in names.items() if name is None or name in used]
