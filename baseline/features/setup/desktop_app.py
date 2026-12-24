"""The profile that the agent's desktop app uses on this machine: stated in the machine file, given, or asked for, and the variables that point the app at it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Collection, List, Sequence, Tuple

from baseline.features.launching.ready import ReadyProfile, stored_launch_facts
from baseline.features.machines.machine_files import CLOUD_PROFILE_FIELD, DESKTOP_APP_PROFILE_FIELD, MachineFile
from baseline.features.setup.questions import QuestionsStopped
from baseline.features.setup.setup_run import SetupRun
from baseline.features.wired_folder.location import wired_folder_of

# CORE - DESKTOP APP ---------------------------------------------------------------- #


def settle_app_profiles(run: SetupRun, machine_file: MachineFile, given: str, names: Collection[str]) -> None:
    """Put the profile given for the desktop app in the machine file, and note each name, given or stated, that no profile has."""
    if given and given in names:
        machine_file.data[DESKTOP_APP_PROFILE_FIELD] = given
    elif given:
        run.leave(f"Correct `--desktop-app-profile {given}`: no profile has that name")
    for field, name in ((CLOUD_PROFILE_FIELD, machine_file.cloud_profile), (DESKTOP_APP_PROFILE_FIELD, machine_file.desktop_app_profile)):
        if name and name not in names:
            run.leave(f"Correct `{field}` in {machine_file.path}: no profile has the name {name}")


def app_variables(ready: ReadyProfile) -> List[Tuple[str, str]]:
    """Give the variable of the desktop app of each brand that a profile is wired for, with the profile's wired folder as its value."""
    found: List[Tuple[str, str]] = []
    for brand in ready.wired_brands:
        facts = stored_launch_facts(ready.folder, brand)
        if facts is not None and facts.desktop is not None and facts.desktop.variable:
            found.append((facts.desktop.variable, str(wired_folder_of(Path(ready.folder), brand))))
    return found


def ask_app_profile(run: SetupRun, machine_file: MachineFile, readies: Sequence[ReadyProfile]) -> None:
    """Ask which profile the desktop app uses, when the machine file names none and an agent of some profile has such an app. An interrupt ends the questions and leaves this one to do, since a later run does not ask it."""
    names = [ready.name for ready in readies if app_variables(ready)]
    if not names or machine_file.desktop_app_profile or not run.questions.interactive:
        return
    print("\nNo launcher starts the desktop app of an agent, so it uses one profile on this machine. Which one?")
    try:
        chosen = run.questions.ask_choice(names, empty_means="none, which leaves the app alone")
    except QuestionsStopped:
        run.stop_asking()
        run.leave(f"Run setup again with `--desktop-app-profile <profile>` when the agent's desktop app is to use one of these: {', '.join(names)}")
        return
    if chosen is not None:
        machine_file.data[DESKTOP_APP_PROFILE_FIELD] = names[chosen]
