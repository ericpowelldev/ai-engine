"""Shared kit of the tests of this wiring: the module's names and the context of a connector for a phase."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping, Optional

from baseline.connectors.session_context import Amender, Handoffs, ModuleFacts, ProfileFacts, SessionEnvs, SessionFacts, context_for
from baseline.issues.issues import Issues
from baseline.wired_folder.places import places_of
from baseline.wired_folder.writer import Writer
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
FIXTURES_FOLDER = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_KEY = path_key(MODULE_FOLDER)
PLATFORM = "linux"

PROFILE_NAME = "bakery"

# HELPERS ---------------------------------------------------------------- #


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
        places=places_of(profile, root / "engine", {MODULE_KEY: MODULE_FOLDER}),
        wired_folder=str(writer.wired_folder),
        profile=ProfileFacts(PROFILE_NAME, str(profile)),
        project_profile=None,
        modules=(ModuleFacts(MODULE_KEY, str(MODULE_FOLDER)),),
        brand=BRAND,
        platform=PLATFORM,
        envs=SessionEnvs({}, frozenset()),
        issues=issues,
        handoffs=handoffs,
        amender=Amender([], [MODULE_KEY], issues),
    )
    declaration = SimpleNamespace(options=json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"])
    module = SimpleNamespace(key=MODULE_KEY, folder=str(MODULE_FOLDER), settings={} if settings is None else settings, declaration=declaration)
    return context_for(facts, module, function_name, phase, writer, contributions)
