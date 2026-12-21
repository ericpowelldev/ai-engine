"""The parts of the engine that name no brand of agent, and the brands that modules wire for."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Container, Iterable, List

from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

MODULES_FOLDER = "modules"
WIRING_FOLDER = "wiring"
SHARED_WIRING_FOLDER = "shared"

# The folders of the engine's root that name no brand, whole, and the engine's documents and examples besides the files directly at its root, each relative to the engine's root.
NEUTRAL_ENGINE_FOLDERS = (FIXTURES_FOLDER, TESTS_FOLDER, "baseline", "lib", "profiles", "templates")
ENGINE_DOCUMENTS = ("docs", "examples", f"{MODULES_FOLDER}/README.md")

# HELPERS ---------------------------------------------------------------- #


def _is_skipped_name(name: str) -> bool:
    """Tell whether a folder of `wiring/` is no brand: hidden, or a cache or a test folder."""
    return name.startswith((".", "_"))


def _is_wiring_of_engine_module(folder: Path) -> bool:
    """Tell whether a folder is the `wiring/` of a module: a folder of a `modules/` folder, at any depth."""
    return folder.name == WIRING_FOLDER and folder.parent.parent.name == MODULES_FOLDER


def _is_wiring_of_fixture_module(folder: Path) -> bool:
    """Tell whether a folder is the `wiring/` of a fixture module: a `wiring/` folder at any depth under a fixtures folder."""
    return folder.name == WIRING_FOLDER and FIXTURES_FOLDER in folder.parts


def _files_under(
    place: Path,
    skipped: Container[str],
    with_hidden: bool,
    brands: Container[str],
    is_module_wiring: Callable[[Path], bool] = lambda _folder: False,
) -> List[Path]:
    """List the files of a file or a folder in path order, leaving out the skipped folders, hidden folders unless asked for, and each `<brand>/` of the brands directly in a folder that `is_module_wiring` accepts."""
    place = Path(place)
    if place.is_file():
        return [place]
    files: List[Path] = []
    for current, folders, names in os.walk(place):
        in_wiring = is_module_wiring(Path(current))
        folders[:] = sorted(name for name in folders if name not in skipped and (with_hidden or not name.startswith(".")) and not (in_wiring and name in brands))
        files.extend(Path(current) / name for name in sorted(names))
    return files


# CORE - NEUTRAL PARTS ---------------------------------------------------------------- #


def neutral_module_files(module: Path, brands: Container[str]) -> List[Path]:
    """List the files of a module that name no brand: the module whole, hidden folders, tests, and fixtures included, except caches and each `<brand>/` of the brands in the module's `wiring/`, `__tests__/wiring/`, and `__fixtures__/wiring/`."""
    module = Path(module)
    brand_parents = {module / WIRING_FOLDER, module / TESTS_FOLDER / WIRING_FOLDER, module / FIXTURES_FOLDER / WIRING_FOLDER}
    return _files_under(module, {CACHE_FOLDER}, True, brands, lambda folder: folder in brand_parents)


def neutral_engine_files(root: Path, brands: Container[str]) -> List[Path]:
    """List the files under an engine's root that name no brand and are not a module's: the files directly at the root, the neutral folders whole, with tests and without hidden folders, each `wiring/<brand>/` of a fixture module in them left out, then the documents and examples, hidden folders included, each `wiring/<brand>/` of a module in them left out."""
    root = Path(root)
    files: List[Path] = sorted(path for path in root.iterdir() if path.is_file()) if root.is_dir() else []
    for name in NEUTRAL_ENGINE_FOLDERS:
        files.extend(_files_under(root / name, {CACHE_FOLDER}, False, brands, _is_wiring_of_fixture_module) if (root / name).exists() else [])
    for name in ENGINE_DOCUMENTS:
        files.extend(_files_under(root / name, {CACHE_FOLDER}, True, brands, _is_wiring_of_engine_module) if (root / name).exists() else [])
    return files


def brands_of(modules: Iterable[Path]) -> List[str]:
    """List, in name order, the brands that the modules wire for: the folders of their `wiring/` other than the shared one."""
    brands = set()
    for module in modules:
        wiring = Path(module) / WIRING_FOLDER
        if wiring.is_dir():
            brands.update(entry.name for entry in wiring.iterdir() if entry.is_dir() and entry.name != SHARED_WIRING_FOLDER and not _is_skipped_name(entry.name))
    return sorted(brands)
