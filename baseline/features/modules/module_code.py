"""The packages through which a module's own code is imported: each module's folder is one package, so a file imports another file of its module by a relative import that follows the folders.

In `features/<topic>/wiring/<brand>/connectors.py`, `from . import sibling` reaches the same folder, `from ..shared.lines import f` the shared wiring, `from ...ledger import f` the file `ledger.py` of the feature, and `from ....other.ledger import f` a file of another feature. In `features/<topic>/scripts/report.py`, `from ..ledger import f` reaches `ledger.py`. The package is named by the module's key, so two modules never clash. The baseline's package is `baseline`, the one its code is imported by everywhere.

The code of a module outside the engine's folder is imported without writing bytecode, so that nothing is written into a project.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import os
import sys
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
from pathlib import Path
from types import ModuleType
from typing import List, Optional, Sequence

from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_ROOT, MODULE_FILE_NAME
from lib.names.names import is_inside, path_key, real_path, same_folder

# CONSTANTS ---------------------------------------------------------------- #

# The package that holds the package of every module but the baseline, as `engine_modules.<module key>`.
PACKAGES_ROOT = "engine_modules"

# HELPERS ---------------------------------------------------------------- #


def _register(name: str, folders: List[str]) -> None:
    """List a package that has no file and searches the given folders, unless it is listed."""
    if name not in sys.modules:
        package = ModuleType(name)
        package.__path__ = folders  # type: ignore[attr-defined]
        sys.modules[name] = package


def _module_folder_of(path: str) -> str:
    """Give the folder of the module that a file belongs to: the nearest folder above it with a `module.json`. Raises ImportError when there is none."""
    for folder in Path(path).parents:
        if (folder / MODULE_FILE_NAME).is_file():
            return str(folder)
    raise ImportError(f"{path} belongs to no module: no folder above it holds a {MODULE_FILE_NAME}")


# CORE - OUTSIDE CODE ---------------------------------------------------------------- #


class OutsideCodeLoader(SourceFileLoader):
    """The loader of a Python file outside the engine's folder, which keeps no bytecode."""

    def set_data(self, path: str, data: bytes, **_options: object) -> None:
        """Write nothing."""


class OutsideCodeFinder:
    """The finder of the code of every module but the baseline, which gives a file outside the engine's folder the loader that writes nothing."""

    @staticmethod
    def find_spec(name: str, path: Optional[Sequence[str]] = None, target: Optional[ModuleType] = None) -> Optional[ModuleSpec]:
        """Find a file or a folder of a module's package as Python does, or give None for any other name."""
        if not name.startswith(f"{PACKAGES_ROOT}."):
            return None
        spec = PathFinder.find_spec(name, path, target)
        if spec is not None and isinstance(spec.loader, SourceFileLoader) and not is_inside(spec.origin, ENGINE_ROOT):
            spec.loader = OutsideCodeLoader(name, spec.origin)
        return spec


sys.meta_path.insert(0, OutsideCodeFinder)

# CORE - MODULE CODE ---------------------------------------------------------------- #


def module_package(module_folder: str) -> str:
    """Give the name of the package of a module's folder, listed so that its files can be imported. The package searches the folder itself, never a link to it, since every link gives the same name and one can be deleted while the process runs."""
    if same_folder(module_folder, os.path.join(ENGINE_ROOT, BASELINE_FOLDER_NAME)):
        return BASELINE_FOLDER_NAME
    name = f"{PACKAGES_ROOT}.{path_key(module_folder)}"
    _register(PACKAGES_ROOT, [])
    _register(name, [real_path(module_folder)])
    return name


def package_of(path: object) -> str:
    """Give the package of a file of a module, from which its relative imports start. Raises ImportError for a file of no module."""
    path = os.path.abspath(str(path))
    module_folder = _module_folder_of(path)
    return ".".join([module_package(module_folder), *Path(path).parent.relative_to(module_folder).parts])


def import_module_file(path: object) -> ModuleType:
    """Import a Python file of a module by its path, inside its module's package, once per process. Raises ImportError for a missing file or a file of no module, and the file's own error when it fails to run."""
    return importlib.import_module(f"{package_of(path)}.{Path(str(path)).stem}")


def forget_module_code(module_folder: str) -> None:
    """Forget the code imported from a module's folder, so that the next import reads its files again. The baseline's code stays."""
    package = module_package(module_folder)
    if package == BASELINE_FOLDER_NAME:
        return
    for name in [name for name in sys.modules if name == package or name.startswith(package + ".")]:
        del sys.modules[name]
