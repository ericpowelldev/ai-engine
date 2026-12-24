"""The step of setup that changes the machine: show the change, ask for it, make it, and note what is left of it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence, Tuple

from baseline.features.launching.machine_changes import PlannedChange, make_change, planned_change
from baseline.features.setup.questions import QuestionsStopped
from baseline.features.setup.setup_run import SetupRun

# HELPERS ---------------------------------------------------------------- #


def _show(planned: PlannedChange) -> None:
    """Show the place of a change and its exact lines, or say that the engine's lines there go."""
    if not planned.lines:
        print(f"\nThe engine's own lines in {planned.place} are no longer needed, so this change takes them out.")
        return
    purpose = "so that the launchers start in any folder" + (" and the desktop app finds its profile" if planned.desktops else "")
    print(f"\nThese lines belong in {planned.place}, {purpose}:")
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


# CORE - CHANGE STEP ---------------------------------------------------------------- #


def change_machine(run: SetupRun, desktops: Sequence[Tuple[str, str]], startup_file: Optional[str], is_accepted: bool) -> None:
    """Make the change to the machine when one is needed and accepted, beforehand or by the person, and note what is left of it."""
    planned = planned_change(run.engine_root, run.machine, run.environ, desktops=desktops, startup_file=Path(startup_file) if startup_file else None)
    for other in planned.others if planned.startup_file else ():
        run.leave(f"Remove the line that sets the desktop app's variable a second time: {other}")
    if planned.problem:
        run.leave(f"Correct what keeps the launchers off the path, then run setup again: {planned.problem}")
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
