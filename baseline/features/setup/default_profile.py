"""The default profile of this machine, which an agent uses when it starts with no launcher, as its desktop app does: stated in the machine file, given, or asked for, and the variables and the commands that point the agent at it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Collection, List, Sequence, Tuple

from baseline.features.launching.plain_commands import PlainCommand, can_be_function
from baseline.features.launching.ready import ReadyProfile, stored_launch_facts
from baseline.features.machines.machine_files import DEFAULT_PROFILE_FIELD, MachineFile
from baseline.features.setup.questions import QuestionsStopped
from baseline.features.setup.setup_run import SetupRun
from baseline.features.wired_folder.location import wired_folder_of

# CORE - DEFAULT PROFILE ---------------------------------------------------------------- #


def settle_default_profile(run: SetupRun, machine_file: MachineFile, given: str, names: Collection[str]) -> None:
    """Put the default profile given in the machine file, and note a name, given or stated, that no profile in use on this machine has."""
    if given and given in names:
        machine_file.data[DEFAULT_PROFILE_FIELD] = given
    elif given:
        run.leave(f"Correct `--default-profile {given}`: no profile in use on this machine has that name")
    stated = machine_file.default_profile
    if stated and stated not in names:
        run.leave(f"Correct `{DEFAULT_PROFILE_FIELD}` in {machine_file.path}: no profile in use on this machine has the name {stated}")


def app_variables(ready: ReadyProfile) -> List[Tuple[str, str]]:
    """Give the variable of the desktop app of each brand that a profile is wired for, with the profile's wired folder as its value."""
    found: List[Tuple[str, str]] = []
    for brand in ready.wired_brands:
        facts = stored_launch_facts(ready.folder, brand)
        if facts is not None and facts.desktop is not None and facts.desktop.variable:
            found.append((facts.desktop.variable, str(wired_folder_of(Path(ready.folder), brand))))
    return found


def plain_commands_of(ready: ReadyProfile) -> List[PlainCommand]:
    """Give the agent's own command of each brand that a profile has a launcher for, when a shell function can have its name."""
    found: List[PlainCommand] = []
    for brand, launcher in ready.launchers.items():
        facts = stored_launch_facts(ready.folder, brand)
        if facts is not None and can_be_function(facts.program):
            found.append(PlainCommand(facts.program, launcher))
    return found


def ask_default_profile(run: SetupRun, machine_file: MachineFile, readies: Sequence[ReadyProfile]) -> None:
    """Ask which profile is the default, when the machine file names none and an agent of some profile has a desktop app that a variable points, or a command of its own that a shell function can have. An interrupt ends the questions and leaves this one to do, since a later run does not ask it."""
    names = [ready.name for ready in readies if app_variables(ready) or plain_commands_of(ready)]
    if not names or machine_file.default_profile or not run.questions.interactive:
        return
    print("\nAn agent that starts with no launcher, as its desktop app does, uses the default profile of this machine. Which one is it?")
    try:
        chosen = run.questions.ask_choice(names, empty_means="none, which leaves such an agent alone")
    except QuestionsStopped:
        run.stop_asking()
        run.leave(f"Run setup again with `--default-profile <profile>` when one of these is to be the default: {', '.join(names)}")
        return
    if chosen is not None:
        machine_file.data[DEFAULT_PROFILE_FIELD] = names[chosen]
