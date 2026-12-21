"""Loading a Python file by its path as a module object, for files that are not part of a package."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Optional

from lib.names.names import path_hash

# CONSTANTS ---------------------------------------------------------------- #

# A file loaded with no name is listed under this prefix and its path hash, so two files of one bare name in two folders are two modules.
PATH_MODULE_NAME_PREFIX = "engine_file_"

# HELPERS ---------------------------------------------------------------- #


def _loaded_from(name: str, path: Path):
    """Give the module listed under the name when it was loaded from this path, else None."""
    module = sys.modules.get(name)
    origin = getattr(module, "__file__", None)
    if module is None or origin is None or Path(origin).resolve() != path.resolve():
        return None
    return module


# CORE - PYTHON FILES ---------------------------------------------------------------- #


def path_module_name(path) -> str:
    """Give the name under which a file loaded with no name is listed: the prefix and the hash of the file's real path."""
    return f"{PATH_MODULE_NAME_PREFIX}{path_hash(path)}"


def load_python_file(path, name: Optional[str] = None, *, once: bool = False) -> ModuleType:
    """Load a Python file as a module listed in `sys.modules` under the name, or under `path_module_name(path)` when no name is given, writing no bytecode. `once` gives the module already listed under that name when it came from the same path. Raises ImportError naming the file when there is no such file, and the file's own error when it fails to run, with the name unlisted again."""
    path = Path(path)
    name = path_module_name(path) if name is None else name
    if once:
        loaded = _loaded_from(name, path)
        if loaded is not None:
            return loaded
    spec = importlib.util.spec_from_file_location(name, str(path)) if path.is_file() else None
    if spec is None or spec.loader is None:
        raise ImportError(f"{path} cannot be loaded as a Python file")
    module = importlib.util.module_from_spec(spec)
    # The module is listed before it runs, since a data class in it looks its module up there.
    sys.modules[name] = module
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return module
