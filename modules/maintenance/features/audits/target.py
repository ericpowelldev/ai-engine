"""What an audit judges: one module, or the engine without its modules, and the files of it that an audit reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Tuple

from baseline.features.entry.script_session import script_engine_root
from baseline.file_names import ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME
from lib.names.names import path_key, same_folder

from .rules.files import TEXT_SUFFIXES, list_text_files

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class AuditTarget:
    """What is audited: its folder, with links followed, its key, and whether it is the engine and no module."""

    folder: Path
    key: str
    is_engine: bool = False

    @property
    def left_out(self) -> Tuple[Path, ...]:
        """Give the folders of the target that no audit of it reads: each module of the engine's `modules/`, which is a target of its own."""
        declarations = (self.folder / MODULES_FOLDER_NAME).glob(f"*/{MODULE_FILE_NAME}") if self.is_engine else ()
        return tuple(sorted(declaration.parent for declaration in declarations))

    def files(self, suffixes: Iterable[str] = TEXT_SUFFIXES, *, with_fixtures: bool = False, with_set_apart: bool = False, with_tests: bool = True) -> List[Path]:
        """List the files of the target with one of the suffixes, in path order, with the planted pieces and the exceptions of its `audit/` folder only when asked."""
        return list_text_files(self.folder, suffixes, with_fixtures, with_tests, self.left_out, with_set_apart)

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_KEY = "engine"

# HELPERS ---------------------------------------------------------------- #


def add_target_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the arguments that choose what a script audits, which `choose_target` reads."""
    parser.add_argument("folder", nargs="?", help="the folder of the module or of the engine, by default the engine of --root")
    parser.add_argument("--root", help="the engine's folder, by default the session's engine, else the engine that runs this script")


def is_in_engine(folder: Path, engine_root: Path) -> bool:
    """Tell whether a folder is the engine's root or lies inside it."""
    place, root = Path(folder).resolve(), Path(engine_root).resolve()
    return place == root or root in place.parents

# CORE - TARGET ---------------------------------------------------------------- #


def choose_target(folder: object, root: object, environ: Mapping[str, str]) -> Tuple[Optional[AuditTarget], str]:
    """Give the module or the engine whose folder is named, or with no folder the engine at the root given, else the session's, else the one that runs the script, or None and the problem."""
    if root and not Path(str(root)).is_dir():
        return None, f"{root} is not a folder"
    if folder is None:
        return AuditTarget(Path(os.path.realpath(script_engine_root(environ, root))), ENGINE_KEY, is_engine=True), ""
    target, problem = resolve_target(folder)
    if target is not None and target.is_engine and root and not same_folder(target.folder, root):
        return None, f"{folder} and the root {root} are two engines: name the one to audit"
    return target, problem


def resolve_target(argument: object) -> Tuple[Optional[AuditTarget], str]:
    """Give the module or the engine whose folder is named, from the current folder when the path is relative, or None and the problem."""
    folder = Path(os.path.realpath(str(argument)))
    if (folder / MODULE_FILE_NAME).is_file():
        return AuditTarget(folder, path_key(folder)), ""
    if (folder / ENGINE_VERSION_FILE_NAME).is_file():
        return AuditTarget(folder, ENGINE_KEY, is_engine=True), ""
    return None, f"{argument} is neither a module, a folder with a {MODULE_FILE_NAME}, nor an engine, a folder with a {ENGINE_VERSION_FILE_NAME}"
