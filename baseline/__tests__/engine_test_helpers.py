"""Helpers shared by the engine's tests: writing files and programs, listing files, the stand-in that refuses the Windows shell, a temporary engine root of links to the real engine, a wiring run of a temporary profile that loads given modules, and the wiring of a procedure that a module amends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Union
from unittest import mock

from baseline.connectors.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_CONFIG_FILE_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    STOCK_PROFILE_FOLDER_NAME,
)
from lib.audits.brand_words import BRAND_MODULE_PREFIX
from lib.audits.neutral_parts import WIRING_FOLDER, brands_of

# TYPES ---------------------------------------------------------------- #

# A path as a test gives it: a text or a path.
GivenPath = Union[str, Path]


@dataclass(frozen=True)
class LoadedModule:
    """A module that a temporary profile loads: its folder, its entry name (the folder's name when None), its settings in the module config (none written when None), and its `enabled` flag (none written when None)."""

    folder: Path
    name: Optional[str] = None
    settings: Optional[dict] = None
    enabled: Optional[bool] = None

    @property
    def entry_name(self) -> str:
        """Give the name of the module's entry in the load order and the module config."""
        return self.name if self.name is not None else Path(self.folder).name


@dataclass(frozen=True)
class TemporaryWiring:
    """What a wiring run of a temporary profile gives a test: the run's result, the wired folder, the profile folder, the engine root, and the home."""

    result: WireProfileResult
    wired_folder: Path
    profile: Path
    engine: Path
    home: Path


# CONSTANTS ---------------------------------------------------------------- #

# The real engine's root, with every link followed.
ENGINE_SOURCE_ROOT = Path(__file__).resolve().parents[2]

PROGRAM_MODE = 0o755

# The parts of the real engine that a temporary engine root of a wiring run links by default.
WIRING_ENGINE_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME)

# The parts of the real engine that a temporary engine root copies and never links, because a wiring writes a profile's `.local/` inside the profile's folder.
WRITTEN_ENGINE_PARTS = (PROFILES_FOLDER_NAME,)
DEFAULT_PROFILE_NAME = "notebook"
DEFAULT_PLATFORM = "linux"

# The text inside the amendable part of the procedure that `wire_with_wrap_procedure` writes.
WRAP_PROCEDURE_BODY = "Bring the till sheet up to date."

# CORE - FILES ---------------------------------------------------------------- #


def write_text(path: GivenPath, text: str) -> None:
    """Write a text, creating the folders above it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def write_json(path: GivenPath, data: object) -> None:
    """Write a value as JSON, creating the folders above it."""
    write_text(path, json.dumps(data))


def write_program(path: GivenPath, text: str) -> None:
    """Write an executable program, creating the folders above it."""
    write_text(path, text)
    Path(path).chmod(PROGRAM_MODE)


def files_under(folder: Path) -> List[str]:
    """List every file under a folder by its path relative to it, in order."""
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


# CORE - WINDOWS SHELL ---------------------------------------------------------------- #


def refuse_windows_shell(script: str) -> str:
    """Stand in for the Windows shell, which no test on a temporary Mac may reach."""
    raise AssertionError("the Windows shell was called")


# CORE - TEMPORARY ENGINE ---------------------------------------------------------------- #


def link_engine_parts(engine: Path, parts: Sequence[str]) -> Path:
    """Make a temporary engine root whose parts are links to those of the real engine, except the parts that a run writes below, which are copies. The root keeps its own path, so its `.local/` stays temporary."""
    engine.mkdir(parents=True, exist_ok=True)
    for part in parts:
        if part in WRITTEN_ENGINE_PARTS:
            shutil.copytree(ENGINE_SOURCE_ROOT / part, engine / part, ignore=shutil.ignore_patterns(LOCAL_FOLDER_NAME, "__pycache__"))
        else:
            (engine / part).symlink_to(ENGINE_SOURCE_ROOT / part)
    return engine


def write_stock_profile(engine: Path, modules: Optional[Sequence[Tuple[str, str]]] = None) -> Path:
    """Write the engine's own profile of a temporary engine root, with a load order that lists each module by its name and its path when modules are given, and give its folder."""
    stock = Path(engine) / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME
    write_json(stock / PROFILE_FILE_NAME, {"name": STOCK_PROFILE_FOLDER_NAME})
    if modules is not None:
        write_json(stock / LOAD_ORDER_FILE_NAME, {"modules": [{"name": name, "path": path} for name, path in modules]})
    return stock


# CORE - TEMPORARY WIRING ---------------------------------------------------------------- #


def agent_module_folder(brand: str) -> Path:
    """Give the folder of a brand's agent module in the real engine."""
    return ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / f"{BRAND_MODULE_PREFIX}{brand}"


def stock_brand() -> str:
    """Give the first brand that the engine's stock agent modules wire for, the brand that a neutral test wires with."""
    agent_modules = sorted((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME).glob(f"{BRAND_MODULE_PREFIX}*"))
    return brands_of(agent_modules)[0]


def _constant_of_wiring_file(module_name: str, brand: str, file_name: str, constant: str) -> str:
    """Read a constant from a file in the `wiring/<brand>/` of a real engine module, by loading the file."""
    path = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / module_name / WIRING_FOLDER / brand / file_name
    spec = importlib.util.spec_from_file_location(f"{brand}_{path.stem}", path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return getattr(loaded, constant)


def instruction_file_name(brand: str) -> str:
    """Read the name of the always-on file of a brand from the constant of its agent module's always-on connector."""
    return _constant_of_wiring_file(f"{BRAND_MODULE_PREFIX}{brand}", brand, "always_on_file.py", "INSTRUCTION_FILE")


def session_env_file_variable(brand: str) -> str:
    """Read the name of the variable through which a brand's agent names the file of a session's exports, from the session-values module's start action."""
    return _constant_of_wiring_file("session-values", brand, "session_start.py", "ENV_FILE_VARIABLE")


def _load_order_entry(module: LoadedModule) -> dict:
    """Give a module's entry in a profile's load order."""
    entry = {"name": module.entry_name, "path": str(module.folder)}
    if module.enabled is not None:
        entry["enabled"] = module.enabled
    return entry


def write_temporary_profile(profile: Path, brand: str, modules: Sequence[LoadedModule]) -> None:
    """Write a profile that names a brand, its module config when a module has settings, and its local load order of the modules."""
    write_json(profile / PROFILE_FILE_NAME, {"name": profile.name, "brands": [brand]})
    settings = {module.entry_name: module.settings for module in modules if module.settings is not None}
    if settings:
        write_json(profile / MODULE_CONFIG_FILE_NAME, {"modules": settings})
    else:
        (profile / MODULE_CONFIG_FILE_NAME).unlink(missing_ok=True)
    write_json(profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": [_load_order_entry(module) for module in modules]})


def wire_temporary_profile(
    root: Path,
    brand: str,
    modules: Sequence[LoadedModule],
    *,
    profile_name: str = DEFAULT_PROFILE_NAME,
    platform: str = DEFAULT_PLATFORM,
    engine_parts: Sequence[str] = WIRING_ENGINE_PARTS,
) -> TemporaryWiring:
    """Wire, for a brand, a profile under a temporary folder that loads the given modules, on an engine root and a home under the same folder, with `HOME` naming that home and `PATH` naming an empty folder of programs during the run, so wiring starts no program. A second call on the same folder keeps its engine root and rewrites the profile."""
    home = root / "home"
    home.mkdir(parents=True, exist_ok=True)
    engine = root / "engine"
    if not engine.exists():
        link_engine_parts(engine, engine_parts)
    stock = write_stock_profile(engine)
    profile = root / "profiles" / profile_name
    write_temporary_profile(profile, brand, modules)
    programs = root / "programs"
    programs.mkdir(exist_ok=True)
    with mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home), "PATH": str(programs)}):
        result = wire_profile(str(profile), brand, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform=platform)
    return TemporaryWiring(result, result.wired_folder, profile, engine, home)


# CORE - WRAP PROCEDURE WIRING ---------------------------------------------------------------- #


def wire_with_wrap_procedure(
    root: Path,
    brand: str,
    module_folder: Path,
    amendments_module_folder: Path,
    target: str,
    part: str,
    *,
    brings_wrap: bool = True,
    with_amendments_module: bool = True,
) -> WireProfileResult:
    """Wire a temporary profile that loads a module, a fixture module bringing a procedure named `target` with an amendable part (none when `brings_wrap` is false), the amendments module (unless `with_amendments_module` is false), and the agent module of the brand."""
    fixture = root / "fixtures" / "bakery-day"
    (fixture / "procedures").mkdir(parents=True)
    write_json(fixture / MODULE_FILE_NAME, {"name": fixture.name, "engine_version": "1.0.0", "options": {}, "content_types": [], "scripts": {}})
    if brings_wrap:
        procedure = f"---\ndescription: Wrap the day of the bakery.\nstarted_by: both\n---\n\n# Wrap\n\n<!-- amendable: {part} -->\n{WRAP_PROCEDURE_BODY}\n<!-- /amendable -->\n"
        write_text(fixture / "procedures" / f"{target}.md", procedure)
    modules = [LoadedModule(module_folder), LoadedModule(fixture)]
    if with_amendments_module:
        modules.append(LoadedModule(amendments_module_folder))
    modules.append(LoadedModule(agent_module_folder(brand), settings={"install_plugins": False}))
    return wire_temporary_profile(root / "profile", brand, modules).result


def wired_procedure_text(result: WireProfileResult, target: str) -> str:
    """Read the one wired file of the procedure `target`, failing when there is not exactly one."""
    found = [path for path in files_under(result.wired_folder) if target in Path(path).parts or Path(path).stem == target]
    if len(found) != 1:
        raise AssertionError(f"expected one wired file of {target}, found {found}")
    return (result.wired_folder / found[0]).read_text(encoding="utf-8")


def amendment_added_text(amendment_file: Path) -> str:
    """Read the text under the first heading of an amendment file, failing when it is empty."""
    added = re.split(r"^## .*$", amendment_file.read_text(encoding="utf-8"), flags=re.MULTILINE)[1].strip()
    if not added:
        raise AssertionError(f"{amendment_file} adds no text")
    return added
