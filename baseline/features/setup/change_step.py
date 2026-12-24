"""The step of setup that changes the machine: show the change, ask for it, make it, and note what is left of it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from baseline.features.launching.machine import WINDOWS
from baseline.features.launching.machine_changes import PlannedChange, make_change, planned_change, planned_powershell_changes
from baseline.features.launching.plain_commands import PlainCommand
from baseline.features.launching.powershell_profiles import find_powershell_profiles
from baseline.features.setup.questions import QuestionsStopped
from baseline.features.setup.setup_run import SetupRun

# HELPERS ---------------------------------------------------------------- #


def _purpose_of(planned: PlannedChange) -> str:
    """Say what the lines of a change are for."""
    purposes = [
        *(["the launchers start in any folder"] if planned.bin_folder else []),
        *(["the desktop app finds its profile"] if planned.desktops else []),
        *([f"{', '.join(command.program for command in planned.commands)} wires the default profile before it starts"] if planned.commands else []),
    ]
    return "so that " + ", and ".join(purposes)


def _show(planned: PlannedChange) -> None:
    """Show the place of a change and its exact lines, or say that the engine's lines there go."""
    if not planned.lines:
        print(f"\nThe engine's own lines in {planned.place} are no longer needed, so this change takes them out.")
        return
    print(f"\nThese lines belong in {planned.place}, {_purpose_of(planned)}:")
    for line in planned.lines:
        print(f"  {line}")
    for other in planned.others:
        print(f"  Note: {other}")


def _is_agreed(run: SetupRun) -> bool:
    """Ask for the change in a terminal, where an interrupt is no, so that the rest of the run still says what is left."""
    try:
        return run.questions.interactive and run.questions.ask_yes("Make this change now?")
    except QuestionsStopped:
        return False


def _say_refusing_policy(program: str) -> None:
    """Say that the execution policy of a PowerShell keeps the agent's own command from wiring first."""
    print(f"\nThe execution policy of {program} lets no profile script run, so there the agent's own command does not wire the default profile first. Its launcher does.")


def _powershell_changes(run: SetupRun, commands: Sequence[PlainCommand]) -> List[PlannedChange]:
    """Plan the change of each profile script of PowerShell that can run, and say which cannot. While a PowerShell does not answer, no noted script loses its alias."""
    profiles, silent = find_powershell_profiles(run.environ) if commands else ([], [])
    for profile in profiles:
        if not profile.runs_scripts:
            _say_refusing_policy(profile.program)
    for program in silent:
        run.leave(f"Correct what keeps {program} from saying where its profile script is, then run setup again: until it does, no profile script of PowerShell loses the alias of the agent's own command")
    return planned_powershell_changes(run.engine_root, [profile.file for profile in profiles if profile.runs_scripts], commands, keeps_others=bool(silent))


# CORE - CHANGE STEP ---------------------------------------------------------------- #


def _settle_change(run: SetupRun, planned: PlannedChange, is_accepted: bool) -> None:
    """Make one planned change when it is needed and accepted, beforehand or by the person, and note what is left of it."""
    for other in planned.others if planned.startup_file else ():
        run.leave(f"Remove the line that sets the desktop app's variable a second time: {other}")
    if planned.problem:
        run.leave(f"Correct what keeps {planned.place} from being changed, then run setup again: {planned.problem}")
        return
    if not planned.needed:
        return
    _show(planned)
    if not planned.by_hand and (is_accepted or _is_agreed(run)):
        problems = make_change(run.engine_root, planned)
        for problem in problems:
            run.leave(f"Correct what kept the change above from being made, then run setup again: {problem}")
        if not problems:
            print("The change is made.")
        return
    by_hand = f"Add the lines above to {planned.place}" if planned.lines else f"Take the engine's lines out of {planned.place}"
    run.leave(by_hand if planned.by_hand else f"{by_hand}, or run setup again with --yes, which does it")


def change_machine(run: SetupRun, desktops: Sequence[Tuple[str, str]], commands: Sequence[PlainCommand], startup_file: Optional[str], is_accepted: bool) -> None:
    """Make each change to the machine that the launchers, the desktop apps, and the agents' own commands need."""
    _settle_change(run, planned_change(run.engine_root, run.machine, run.environ, desktops=desktops, commands=commands, startup_file=Path(startup_file) if startup_file else None), is_accepted)
    if run.machine.platform == WINDOWS:
        for planned in _powershell_changes(run, commands):
            _settle_change(run, planned, is_accepted)
