"""Tell which brands of agent a profile is launched with: those of the agent modules that its load order turns on."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Mapping, Optional

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.features.profiles.envs import resolve_envs
from baseline.features.profiles.layers import read_layers
from baseline.features.profiles.resolve import resolve_load_order
from baseline.features.wiring.wiring_load import SHARED_FOLDER_NAME, WIRING_FOLDER_NAME
from baseline.file_names import PROJECT_PROFILE_FOLDER_NAME, stock_profile_folder_of
from lib.names.names import BRAND_MODULE_PREFIX, is_valid_path_name, real_path

# HELPERS ---------------------------------------------------------------- #


def _agent_brand_of(module_folder: str) -> Optional[str]:
    """Give the brand of an agent module, a folder `agent-<brand>` with a feature that wires for the brand, or None for any other module."""
    name = os.path.basename(os.path.normpath(module_folder))
    brand = name[len(BRAND_MODULE_PREFIX):]
    if not name.startswith(BRAND_MODULE_PREFIX) or brand == SHARED_FOLDER_NAME or not is_valid_path_name(brand):
        return None
    wired = any(folder.is_dir() for folder in (Path(module_folder) / FEATURES_FOLDER_NAME).glob(f"*/{WIRING_FOLDER_NAME}/{brand}"))
    return brand if wired else None


def _is_never_launched(profile_folder: str, engine_root: str) -> bool:
    """Tell whether a profile only serves others: a project's profile, which is laid over the launched one, or the engine's own."""
    is_project_profile = os.path.basename(profile_folder) == PROJECT_PROFILE_FOLDER_NAME
    return is_project_profile or real_path(profile_folder) == real_path(stock_profile_folder_of(engine_root))


# CORE - BRANDS ---------------------------------------------------------------- #


def agent_brands(module_folders: Iterable[str]) -> List[str]:
    """List the brands of the agent modules among some module folders, each once, in order."""
    found = (_agent_brand_of(folder) for folder in module_folders)
    return list(dict.fromkeys(brand for brand in found if brand is not None))


def brands_of_profile(profile_folder: str, home_folder: str, engine_root: str, environ: Optional[Mapping[str, str]] = None) -> List[str]:
    """List the brands that a profile is launched with, from its load order as it is on disk and an environment, the process's own when none is given. The issues of reading it are left to the wiring, which reports them."""
    folder = os.path.abspath(profile_folder)
    if _is_never_launched(folder, engine_root):
        return []
    environ = os.environ if environ is None else environ
    issues = Issues()
    layers = read_layers(folder, None, stock_profile_folder_of(engine_root), home_folder, engine_root, issues, environ)
    entries, _skipped, _named = resolve_load_order(layers.profiles, resolve_envs(layers.env_files, environ), home_folder, engine_root, issues)
    return agent_brands(entry.path for entry in entries if entry.enabled)
