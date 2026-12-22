"""Running a word of the engine's entry script from a module's script, so that a skill states a line that the agent's wiring can allow."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import os
from typing import List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.file_names import SCRIPTS_PACKAGE
from lib.runs.runs import BRAND_OPTION, PROFILE_OPTION, PROJECT_PROFILE_OPTION

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "engine-word"
WIRE_WORD = "wire"

# Each option of `wire`, with the variable of the session that gives it when the line leaves it out.
WIRE_SESSION_OPTIONS = ((PROFILE_OPTION, PROFILE_FOLDER_VARIABLE), (BRAND_OPTION, BRAND_VARIABLE), (PROJECT_PROFILE_OPTION, PROJECT_PROFILE_FOLDER_VARIABLE))

# HELPERS ---------------------------------------------------------------- #


def with_session_options(arguments: Sequence[str], environ: Mapping[str, str]) -> List[str]:
    """Add each option of `wire` that the arguments leave out and the session's variables give."""
    completed = list(arguments)
    for option, variable in WIRE_SESSION_OPTIONS:
        if option not in completed and environ.get(variable):
            completed += [option, environ[variable]]
    return completed


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run_entry_word(allowed_words: Sequence[str], argv: Sequence[str], environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the entry script's word that comes first in the arguments, when the module allows it, with the rest as its arguments. `wire` takes the session's profile, brand, and project profile for each option the arguments leave out."""
    environ = os.environ if environ is None else environ
    if not argv or argv[0] not in allowed_words:
        say(SCRIPT_NAME, f"usage: {SCRIPT_NAME} <word> [arguments...], with a word of: {', '.join(allowed_words)}")
        return USAGE_EXIT_CODE
    word, arguments = argv[0], list(argv[1:])
    if word == WIRE_WORD:
        arguments = with_session_options(arguments, environ)
    script = importlib.import_module(f"{SCRIPTS_PACKAGE}.{word.replace('-', '_')}")
    return script.main(arguments)
