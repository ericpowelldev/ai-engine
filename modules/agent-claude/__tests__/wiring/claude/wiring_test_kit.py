"""Shared kit of the tests of this wiring: the module's names, the import of one wiring file, and the context of a connector for a phase."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping, Optional

from baseline.connectors.session_context import Amender, Handoffs, ModuleFacts, ProfileFacts, SessionEnvs, SessionFacts, context_for
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.issues.issues import Issues
from baseline.wired_folder.places import places_of
from baseline.wired_folder.writer import Writer

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
FIXTURES_FOLDER = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = "agent-claude"
PLATFORM = "linux"

PROFILE_NAME = "bakery"

# HELPERS ---------------------------------------------------------------- #


def wiring_file(file_name: str):
    """Import one file of this wiring as the loader imports the connectors file, so that its relative imports work."""
    wirings = load_wiring([SimpleNamespace(name=MODULE_NAME, folder=str(MODULE_FOLDER))], BRAND, Issues())
    package = wirings[0].connectors[PHASE_HAND][0].function.__module__.rpartition(".")[0]
    return importlib.import_module(f"{package}.{file_name}")


def connector_context(
    root: Path,
    function_name: str,
    phase: str,
    writer: Writer,
    issues: Issues,
    handoffs: Optional[Handoffs] = None,
    contributions: object = None,
    settings: Optional[Mapping[str, object]] = None,
):
    """Build the context that a connector of this module receives in a phase, on a temporary folder: the profile is `bakery` under it and the engine is `engine` under it."""
    handoffs = Handoffs() if handoffs is None else handoffs
    profile = root / PROFILE_NAME
    facts = SessionFacts(
        places=places_of(profile, root / "engine", {MODULE_NAME: MODULE_FOLDER}),
        wired_folder=str(writer.wired_folder),
        profile=ProfileFacts(PROFILE_NAME, str(profile)),
        project_profile=None,
        modules=(ModuleFacts(MODULE_NAME, str(MODULE_FOLDER)),),
        brand=BRAND,
        platform=PLATFORM,
        envs=SessionEnvs({}, frozenset()),
        issues=issues,
        handoffs=handoffs,
        amender=Amender([], [MODULE_NAME], issues),
    )
    module = SimpleNamespace(name=MODULE_NAME, settings={} if settings is None else settings)
    return context_for(facts, module, function_name, phase, writer, contributions)
