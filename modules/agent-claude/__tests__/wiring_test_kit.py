"""Shared kit of the tests of this wiring: the module's names and the context of a connector for a phase."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping, Optional

from baseline.features.wiring.session_context import Amender, Handoffs, ModuleFacts, ProfileFacts, SessionEnvs, SessionFacts, context_for
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.places import places_of
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME, FEATURES_KEY
from baseline.features.wired_folder.writer import Writer
from baseline.features.wiring.wiring_load import WIRING_FOLDER_NAME, connectors_file_of
from baseline.file_names import MODULE_FILE_NAME
from lib.names.names import BRAND_MODULE_PREFIX, path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
BRAND = MODULE_FOLDER.name[len(BRAND_MODULE_PREFIX):]
DECLARATION = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))
MODULE_KEY = path_key(MODULE_FOLDER)
PLATFORM = "linux"

PROFILE_NAME = "bakery"

# HELPERS ---------------------------------------------------------------- #


def brand_wiring_folder(feature: str) -> Path:
    """Give the folder of a feature's wiring for the brand."""
    return Path(connectors_file_of(str(MODULE_FOLDER), feature, BRAND)).parent


def brand_fixtures_folder(feature: str) -> Path:
    """Give the folder of the fixtures of a feature's wiring for the brand."""
    return MODULE_FOLDER / "__fixtures__" / FEATURES_FOLDER_NAME / feature / WIRING_FOLDER_NAME / BRAND


def connector_context(
    root: Path,
    function_name: str,
    phase: str,
    writer: Writer,
    issues: Issues,
    handoffs: Optional[Handoffs] = None,
    texts: object = None,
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
    declaration = SimpleNamespace(default_settings={**DECLARATION["options"], FEATURES_KEY: DECLARATION[FEATURES_KEY]})
    module = SimpleNamespace(key=MODULE_KEY, folder=str(MODULE_FOLDER), settings={} if settings is None else settings, declaration=declaration)
    return context_for(facts, module, function_name, phase, writer, texts)
