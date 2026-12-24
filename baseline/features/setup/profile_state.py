"""Make each profile ready to launch, and say in one line whether it is, with what is left to do for it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
from typing import List

from baseline.features.entry.script_output import say
from baseline.features.launching.machine import bin_folder_of
from baseline.features.launching.ready import ReadyProfile, ready_profile, stored_launch_facts
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.setup.setup_run import SCRIPT_NAME, SetupRun
from lib.names.names import is_inside, launcher_name

# HELPERS ---------------------------------------------------------------- #


def _missing_reason(run: SetupRun, ready: ReadyProfile, brand: str) -> str:
    """Say why a profile has no launcher for a brand, and note what to do about it."""
    launcher = launcher_name(brand, ready.name)
    found = shutil.which(launcher)
    if found and not is_inside(found, bin_folder_of(run.engine_root)):
        folder = os.path.dirname(os.path.abspath(found))
        run.leave(f"Take {folder} off the path of this machine, since its program {launcher} has the name of a launcher of the profile {ready.name}. Then open a new terminal and run setup again")
        return f"another program has the name of its launcher {launcher}, in {folder}"
    run.leave(f"Correct what keeps the profile {ready.name} from its launcher {launcher}, as its line says, then run setup again")
    return "; ".join(ready.lines) or f"its launcher {launcher} was not written"


def _leave_missing_programs(run: SetupRun, ready: ReadyProfile) -> None:
    """Note the program of each agent that this machine does not have."""
    for brand in ready.launchers:
        facts = stored_launch_facts(ready.folder, brand)
        if facts is not None and shutil.which(facts.program, path=run.environ.get("PATH", "")) is None:
            run.leave(f"Install the agent program {facts.program}, which this machine does not have, or put its folder on the path: the launchers start it")


# CORE - PROFILE STATE ---------------------------------------------------------------- #


def made_ready(run: SetupRun, folder: str) -> ReadyProfile:
    """Make a profile ready, with each warning on stderr."""
    ready = ready_profile(folder, engine_root=run.engine_root, machine=run.machine, environ=run.environ)
    for line in ready.lines:
        say(SCRIPT_NAME, line)
    return ready


def state_line(run: SetupRun, ready: ReadyProfile) -> str:
    """Give the one line of a profile: ready with the commands that start it, or not ready with why, and note what is left to do for it."""
    if ready.problem:
        run.leave(f"Correct the profile in {ready.folder}, as its line says, then run setup again")
        return f"{ready.folder}: not ready: {ready.problem}"
    _leave_missing_programs(run, ready)
    brands = brands_of_profile(ready.folder, str(run.machine.home), str(run.engine_root), run.environ)
    parts: List[str] = []
    if ready.launchers:
        parts.append(f"ready, start it with {' or '.join(ready.launchers.values())}")
    parts += [f"not ready for {brand}: {_missing_reason(run, ready, brand)}" for brand in brands if brand not in ready.launchers]
    return f"{ready.name}: " + ("; ".join(parts) or "ready for other profiles to extend, with no command of its own, since it loads no agent")
