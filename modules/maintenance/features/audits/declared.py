"""What a module declares in its `module.json`, read as data, and the options that the generated table of its README shows."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple

from baseline.features.modules.declaration import BRAND_PLACEHOLDER, FEATURES_KEY
from baseline.file_names import MODULE_FILE_NAME
from lib.files.files import read_json_object

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_FOLDER = "content"
CONTENT_TYPES_FIELD = "content_types"
OPTIONS_FIELD = "options"
SCRIPTS_FIELD = "scripts"

# CORE - DECLARED ---------------------------------------------------------------- #


def declared_object(folder: Path) -> dict:
    """Read the `module.json` of a folder, giving an empty object when it cannot be read."""
    try:
        return read_json_object(Path(folder) / MODULE_FILE_NAME)
    except (OSError, ValueError):
        return {}


def script_files(folder: Path) -> List[Path]:
    """List the files that a module names as its scripts, those of a script for each brand included."""
    scripts = declared_object(folder).get(SCRIPTS_FIELD)
    paths = scripts.values() if isinstance(scripts, dict) else ()
    return [file for path in paths if isinstance(path, str) for file in sorted(Path(folder).glob(path.replace(BRAND_PLACEHOLDER, "*")))]


def content_types_of(folder: Path) -> Set[str]:
    """Give the names of the content-types that a module declares."""
    declared = declared_object(folder).get(CONTENT_TYPES_FIELD)
    return set(declared) if isinstance(declared, dict) else set()


def option_names(declared: dict) -> List[Tuple[str, str]]:
    """List each option as its dotted name and its own name. In a module with several features, an object under a feature's name is that feature's group, and its options are listed, not the group."""
    options, features = declared.get(OPTIONS_FIELD), declared.get(FEATURES_KEY)
    if not isinstance(options, dict):
        return []
    groups = features if isinstance(features, dict) and len(features) > 1 else {}
    names: List[Tuple[str, str]] = []
    for name, value in options.items():
        if name in groups and isinstance(value, dict) and value:
            names.extend((f"{name}.{inner}", inner) for inner in value)
        else:
            names.append((name, name))
    return names


def table_options(declared: dict) -> dict:
    """Give what the table of a module's options shows: its options, then its features, which a profile sets as options too. Raises ValueError when either is no object."""
    options, features = declared.get(OPTIONS_FIELD, {}), declared.get(FEATURES_KEY, {})
    for name, value in ((OPTIONS_FIELD, options), (FEATURES_KEY, features)):
        if not isinstance(value, dict):
            raise ValueError(f"the {name} are no object")
    return {**options, FEATURES_KEY: features} if features else options
