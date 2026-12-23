"""The parts of the engine that name no brand of agent, and the brands that modules wire for."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Container, Iterable, List

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILES_FOLDER_NAME, TEMPLATES_FOLDER_NAME

from ..declared import CONTENT_FOLDER
from .files import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER, is_set_apart

# CONSTANTS ---------------------------------------------------------------- #

WIRING_FOLDER = "wiring"
SHARED_WIRING_FOLDER = "shared"

# The place of the agent settings documents in a module, one for each brand, and the suffix of one.
SETTINGS_PLACE = (CONTENT_FOLDER, "settings")
SETTINGS_SUFFIX = ".json"

# The folders of the engine's root that name no brand, whole, and the engine's documents and examples besides the files directly at its root, each relative to the engine's root.
NEUTRAL_ENGINE_FOLDERS = (FIXTURES_FOLDER, TESTS_FOLDER, BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, PROFILES_FOLDER_NAME, TEMPLATES_FOLDER_NAME)
ENGINE_DOCUMENTS = ("docs", "examples", f"{MODULES_FOLDER_NAME}/README.md")

# HELPERS ---------------------------------------------------------------- #


def _is_feature_wiring(folder: Path) -> bool:
    """Tell whether a folder is the `wiring/` of a feature: `features/<feature>/wiring/`, at any depth, also in the tests and the fixtures that mirror a module."""
    return folder.name == WIRING_FOLDER and folder.parent.parent.name == FEATURES_FOLDER_NAME


def _is_wiring_of_fixture_module(folder: Path) -> bool:
    """Tell whether a folder is the `wiring/` of a feature under a fixtures folder."""
    return _is_feature_wiring(folder) and FIXTURES_FOLDER in folder.parts


def _is_brand_settings(path: Path, brands: Container[str]) -> bool:
    """Tell whether a file is the agent settings document of a brand, `content/settings/<brand>.json` of a module."""
    return path.suffix == SETTINGS_SUFFIX and path.stem in brands and path.parts[-3:-1] == SETTINGS_PLACE


def _files_under(
    place: Path,
    skipped: Container[str],
    with_hidden: bool,
    brands: Container[str],
    is_module_wiring: Callable[[Path], bool] = lambda _folder: False,
) -> List[Path]:
    """List the files of a file or a folder in path order, leaving out the skipped folders, hidden folders unless asked for, each `<brand>/` of the brands directly in a folder that `is_module_wiring` accepts, each brand's agent settings document, and the files of an audit that are set apart."""
    place = Path(place)
    if place.is_file():
        return [place]
    files: List[Path] = []
    for current, folders, names in os.walk(place):
        in_wiring = is_module_wiring(Path(current))
        folders[:] = sorted(name for name in folders if name not in skipped and (with_hidden or not name.startswith(".")) and not (in_wiring and name in brands))
        files.extend(path for path in (Path(current) / name for name in sorted(names)) if not _is_brand_settings(path, brands) and not is_set_apart(path))
    return files


# CORE - NEUTRAL PARTS ---------------------------------------------------------------- #


def neutral_module_files(module: Path, brands: Container[str]) -> List[Path]:
    """List the files of a module that name no brand: the module whole, hidden folders, tests, and fixtures included, except caches, and each `features/<feature>/wiring/<brand>/` and `content/settings/<brand>.json` of the brands, in the module and in its tests and fixtures."""
    return _files_under(Path(module), {CACHE_FOLDER}, True, brands, _is_feature_wiring)


def neutral_engine_files(root: Path, brands: Container[str]) -> List[Path]:
    """List the files under an engine's root that name no brand and are not a module's: the files directly at the root, the neutral folders whole, with tests and without hidden folders, then the documents and examples, hidden folders included. What belongs to a brand is left out as in a module: each `features/<feature>/wiring/<brand>/` in the fixtures, the documents, and the examples, and each `content/settings/<brand>.json`."""
    root = Path(root)
    files: List[Path] = sorted(path for path in root.iterdir() if path.is_file()) if root.is_dir() else []
    for name in NEUTRAL_ENGINE_FOLDERS:
        files.extend(_files_under(root / name, {CACHE_FOLDER}, False, brands, _is_wiring_of_fixture_module) if (root / name).exists() else [])
    for name in ENGINE_DOCUMENTS:
        files.extend(_files_under(root / name, {CACHE_FOLDER}, True, brands, _is_feature_wiring) if (root / name).exists() else [])
    return files


def brand_folders(module: Path) -> List[Path]:
    """List the folders of a module that wire for one brand each, `features/<feature>/wiring/<brand>/`, in path order, without the shared, hidden, and cache ones."""
    found = Path(module).glob(f"{FEATURES_FOLDER_NAME}/*/{WIRING_FOLDER}/*")
    return sorted(folder for folder in found if folder.is_dir() and folder.name != SHARED_WIRING_FOLDER and not folder.name.startswith((".", "_")))


def brands_of(modules: Iterable[Path]) -> List[str]:
    """List, in name order, the brands that the features of the modules wire for."""
    return sorted({folder.name for module in modules for folder in brand_folders(module)})
