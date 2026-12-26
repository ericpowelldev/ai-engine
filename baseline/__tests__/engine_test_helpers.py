"""Helpers shared by the engine's tests: writing files and programs, listing files, the stand-in that refuses the Windows shell, a clock that a test moves, a temporary engine root of links to the real engine, a wiring run of a temporary profile that loads given modules, and the wiring of a skill that a module amends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import itertools
import json
import os
import re
import shutil
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Union
from unittest import mock

from baseline.features.issues.issues import module_text
from baseline.features.launching.launcher_texts import CMD_SUFFIX
from baseline.features.launching.launchers import read_record
from baseline.features.launching.machine_changes import MACHINE_KEY
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME, FEATURES_KEY
from baseline.features.modules.module_code import import_module_file
from baseline.features.profiles.merge import lay_over
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.wired_folder.places import Places, places_of
from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.features.wiring.wiring_load import WIRING_FOLDER_NAME, connectors_file_of
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    INHERITED_MODULES_MARK,
    LIB_FOLDER_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PLACES_PATH,
    PROFILE_CONFIGURATION_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LIMITS_KEY,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    PROFILES_FOLDER_NAME,
    STOCK_PROFILE_FOLDER_NAME,
)
from lib.__tests__.links import make_link
from lib.names.names import BRAND_MODULE_PREFIX, path_key, path_words
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.runs.shell import find_bash
from lib.sessions.watching import Clock

# TYPES ---------------------------------------------------------------- #

# A path as a test gives it: a text or a path.
GivenPath = Union[str, Path]


@dataclass(frozen=True)
class LoadedModule:
    """A module that a temporary profile loads: its folder, its options in the configuration, with its feature switches under `features` (none written when None), and its enabled flag (none written when None)."""

    folder: Path
    options: Optional[dict] = None
    enabled: Optional[bool] = None

    @property
    def key(self) -> str:
        """Give the module key that the engine keys the module by: the one made from its folder's path."""
        return path_key(self.folder)


@dataclass(frozen=True)
class TemporaryWiring:
    """What a wiring run of a temporary profile gives a test: the run's result, the wired folder, the profile folder, the engine root, and the home."""

    result: WireProfileResult
    wired_folder: Path
    profile: Path
    engine: Path
    home: Path


class FakeClock:
    """A clock that a test moves: a sleep advances it, so no test waits. Each sleep calls the test's `on_sleep`, when there is one."""

    def __init__(self, start: float, on_sleep: Optional[Callable[[], None]] = None) -> None:
        self.time = start
        self.on_sleep = on_sleep

    def now(self) -> float:
        """Give the fake time."""
        return self.time

    def sleep(self, seconds: float) -> None:
        """Move the fake time forward without waiting, and run the test's `on_sleep`."""
        self.time += seconds
        if self.on_sleep:
            self.on_sleep()

    def clock(self) -> Clock:
        """Give a clock that runs on the fake time."""
        return Clock(now=self.now, sleep=self.sleep)


# CONSTANTS ---------------------------------------------------------------- #

# The real engine's root, with every link followed.
ENGINE_SOURCE_ROOT = Path(__file__).resolve().parents[2]

PROGRAM_MODE = 0o755

# The text of the batch file that starts a program of a test on Windows.
BATCH_TEXT = '@"{interpreter}" "%~dp0{name}" %*\n'

# The parts of the real engine that a temporary engine root of a wiring run links by default.
WIRING_ENGINE_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME)

# The parts of the real engine that a temporary engine root copies and never links, because a wiring writes a profile's `.local/` inside the profile's folder.
WRITTEN_ENGINE_PARTS = (PROFILES_FOLDER_NAME,)
DEFAULT_PROFILE_NAME = "notebook"

# The one feature of an agent module that a test writes.
AGENT_FEATURE = "agent"
DEFAULT_PLATFORM = "linux"

# The feature of a brand's agent module that installs add-ons.
ADDONS_FEATURE = "addons"

# The text inside the amendable part of the skill that `wire_with_skill` brings.
AMENDED_SKILL_BODY = "Bring the till sheet up to date."

# CORE - FILES ---------------------------------------------------------------- #


def write_text(path: GivenPath, text: str) -> None:
    """Write a text, creating the folders above it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def write_json(path: GivenPath, data: object) -> None:
    """Write a value as JSON, creating the folders above it."""
    write_text(path, json.dumps(data))


def write_program(path: GivenPath, text: str) -> None:
    """Write an executable program, creating the folders above it. On Windows, which starts no text file by its first line, a batch file beside it starts it."""
    write_text(path, text)
    Path(path).chmod(PROGRAM_MODE)
    if os.name == "nt":
        interpreter = sys.executable if "python" in text.partition("\n")[0] else find_bash()
        write_text(f"{path}{CMD_SUFFIX}", BATCH_TEXT.format(interpreter=interpreter, name=Path(path).name))


def remove_program(path: GivenPath) -> None:
    """Remove a program that `write_program` wrote, with the batch file of Windows."""
    Path(path).unlink()
    if os.name == "nt":
        Path(f"{path}{CMD_SUFFIX}").unlink()


def started_file(program: GivenPath) -> Path:
    """Give the file by which this system starts a program or a launcher: the batch file beside it on Windows, else the file itself."""
    return Path(f"{program}{CMD_SUFFIX}") if os.name == "nt" else Path(program)


def write_test_places(wired_folder: Path, module_keys: Sequence[str]) -> Places:
    """Write the places file of a test's wired folder, with a module for each key whose folder has the key's name."""
    root = wired_folder.parent
    places = places_of(root / "profile", root / "engine", {key: root / key for key in module_keys})
    write_json(wired_folder / PLACES_PATH, places.to_dict())
    return places


def files_under(folder: Path) -> List[str]:
    """List every file under a folder by its path relative to it, in order."""
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


# CORE - TEMPORARY ENGINE ---------------------------------------------------------------- #


def link_part(source: Path, link: Path) -> None:
    """Link to a file or a folder, or copy a file that Windows lets this account make no link to."""
    try:
        make_link(source, link)
    except unittest.SkipTest:
        shutil.copy2(source, link)


def link_engine_parts(engine: Path, parts: Sequence[str]) -> Path:
    """Make a temporary engine root whose parts are links to those of the real engine, except the parts that a run writes below, which are copies. The root keeps its own path, so its `.local/` stays temporary."""
    engine.mkdir(parents=True, exist_ok=True)
    for part in parts:
        if part in WRITTEN_ENGINE_PARTS:
            shutil.copytree(ENGINE_SOURCE_ROOT / part, engine / part, ignore=shutil.ignore_patterns(LOCAL_FOLDER_NAME, "__pycache__"))
        else:
            link_part(ENGINE_SOURCE_ROOT / part, engine / part)
    return engine


def check_machine_is_unnoted(engine: Path) -> None:
    """Stop a test before it unwires a temporary engine whose record notes a change to the machine: on Windows, taking it back would change the values of the real account, which no temporary home replaces."""
    if MACHINE_KEY in read_record(engine):
        raise AssertionError(f"the record of {engine} notes a change to the machine")


def _short_name(folder: str, taken: Mapping[str, str]) -> str:
    """Give the short name of a module's folder in a test's profile: the words of its folder's name, with a number after it when the name is taken by another folder."""
    words = path_words(folder) or "module"
    names = (words if count == 1 else f"{words}-{count}" for count in itertools.count(1))
    return next(name for name in names if taken.get(name, folder) == folder)


def profile_parts(entries: Sequence[Mapping[str, Any]], inherited: bool = True) -> dict:
    """Give the parts of a profile that load modules, from one object per module: its `path`, and what its configuration states, with a stated `features` in `options` moved beside them. The modules go after the inherited ones, or are the whole order when `inherited` is false. The baseline is named and never listed."""
    modules: Dict[str, str] = {}
    configuration: Dict[str, dict] = {}
    for entry in entries:
        name = _short_name(entry["path"], modules)
        modules[name] = entry["path"]
        stated = {key: value for key, value in entry.items() if key != "path"}
        if FEATURES_KEY in (stated.get("options") or {}):
            stated["options"] = dict(stated["options"])
            stated[FEATURES_KEY] = stated["options"].pop(FEATURES_KEY)
        if stated:
            configuration[name] = stated
    listed = [name for name, path in modules.items() if path != f"{ENGINE_PATH_PREFIX}{BASELINE_FOLDER_NAME}"]
    order = [*([INHERITED_MODULES_MARK] if inherited else []), *listed]
    return {PROFILE_MODULES_KEY: modules, PROFILE_LOAD_ORDER_KEY: order, PROFILE_CONFIGURATION_KEY: configuration}


def stock_limits(changes: Optional[Mapping[str, Any]] = None) -> dict:
    """Read the limits that the engine's own profile states on disk, by group, with a test's changes laid over them value by value."""
    stock = ENGINE_SOURCE_ROOT / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME / PROFILE_FILE_NAME
    limits = json.loads(stock.read_text(encoding="utf-8"))[PROFILE_LIMITS_KEY]
    lay_over(limits, {}, dict(changes or {}), source="")
    return limits


def write_stock_profile(engine: Path, modules: Optional[Sequence[str]] = None, limits: Optional[Mapping[str, Any]] = None) -> Path:
    """Write the engine's own profile of a temporary engine root, which states the real one's limits with the changes given, names the baseline, and loads each module by its path when modules are given, and give its folder. A root without a baseline gets one with no feature, since every profile loads it."""
    baseline = Path(engine) / BASELINE_FOLDER_NAME
    if not baseline.exists():
        write_json(baseline / MODULE_FILE_NAME, {"name": BASELINE_FOLDER_NAME})
    stock = Path(engine) / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME
    parts = profile_parts([{"path": path} for path in modules or ()], inherited=False)
    parts[PROFILE_MODULES_KEY][BASELINE_FOLDER_NAME] = f"{ENGINE_PATH_PREFIX}{BASELINE_FOLDER_NAME}"
    write_json(stock / PROFILE_FILE_NAME, {"name": STOCK_PROFILE_FOLDER_NAME, **parts, PROFILE_LIMITS_KEY: stock_limits(limits)})
    return stock


def write_agent_module(parent: Path, brand: str) -> Path:
    """Write an agent module of a brand that hands nothing, `agent-<brand>`, into a folder of modules, and give its folder."""
    folder = Path(parent) / f"{BRAND_MODULE_PREFIX}{brand}"
    write_json(folder / MODULE_FILE_NAME, {"name": folder.name, FEATURES_KEY: {AGENT_FEATURE: True}})
    Path(connectors_file_of(str(folder), AGENT_FEATURE, brand)).parent.mkdir(parents=True, exist_ok=True)
    return folder


# CORE - TEMPORARY WIRING ---------------------------------------------------------------- #


def module_text_of(folder: GivenPath) -> str:
    """Give a module as the engine's messages show it: the folder that the load order reaches, and the label of its module.json, or the folder alone when it has none."""
    declaration = Path(folder) / MODULE_FILE_NAME
    label = json.loads(declaration.read_text(encoding="utf-8")).get("name") or None if declaration.is_file() else None
    return module_text(os.path.abspath(folder), label)


def module_source(folder: GivenPath) -> str:
    """Give the source that the engine names a module's issues by."""
    return f"module {module_text_of(folder)}"


def agent_module_folder(brand: str) -> Path:
    """Give the folder of a brand's agent module in the real engine."""
    return ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / f"{BRAND_MODULE_PREFIX}{brand}"


def stock_brand() -> str:
    """Give the brand of the first of the engine's stock agent modules, `agent-<brand>`, the brand that a neutral test wires with."""
    agent_modules = sorted((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME).glob(f"{BRAND_MODULE_PREFIX}*"))
    return agent_modules[0].name[len(BRAND_MODULE_PREFIX):]


def _constant_of_wiring_file(module_name: str, brand: str, file_name: str, constant: str) -> str:
    """Read a constant from a file in the brand's wiring of a real engine module, whichever feature holds the file."""
    module = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / module_name
    found = sorted((module / FEATURES_FOLDER_NAME).glob(f"*/{WIRING_FOLDER_NAME}/{brand}/{file_name}"))
    if not found:
        raise AssertionError(f"no feature of {module} has {WIRING_FOLDER_NAME}/{brand}/{file_name}")
    return getattr(import_module_file(found[0]), constant)


def instruction_file_name(brand: str) -> str:
    """Read the name of the always-on file of a brand from the constant of its agent module's always-on connector."""
    return _constant_of_wiring_file(f"{BRAND_MODULE_PREFIX}{brand}", brand, "always_on_file.py", "INSTRUCTION_FILE")


def session_env_file_variable(brand: str) -> str:
    """Read the name of the variable through which a brand's agent names the file of a session's exports, from the session module's start action."""
    return _constant_of_wiring_file("session", brand, "session_start.py", "ENV_FILE_VARIABLE")


def wiring_file(module_folder: GivenPath, feature: str, folder: str, file_name: str) -> ModuleType:
    """Import a file of a feature's `wiring/<folder>/`, `shared` or a brand, as a wiring imports it."""
    return import_module_file(Path(connectors_file_of(str(module_folder), feature, folder)).with_name(f"{file_name}.py"))


def _load_order_entry(module: LoadedModule, brand: str) -> dict:
    """Give what a profile states of a module: its path, and its configuration. The brand's agent module gets the feature `addons` off unless its options state that feature."""
    entry: dict = {"path": str(module.folder)}
    if module.enabled is not None:
        entry["enabled"] = module.enabled
    options = module.options
    if module.folder.name == agent_module_folder(brand).name:
        features = (options or {}).get("features", {})
        options = {**(options or {}), "features": {ADDONS_FEATURE: False, **features}}
    if options is not None:
        entry["options"] = options
    return entry


def write_temporary_profile(profile: Path, brand: str, modules: Sequence[LoadedModule], limits: Optional[Mapping[str, Any]] = None) -> None:
    """Write a profile that loads the modules with their options, and states the limits given."""
    parts = profile_parts([_load_order_entry(module, brand) for module in modules])
    write_json(profile / PROFILE_FILE_NAME, {"name": profile.name, **parts, PROFILE_LIMITS_KEY: dict(limits or {})})


def wire_temporary_profile(
    root: Path,
    brand: str,
    modules: Sequence[LoadedModule],
    *,
    profile_name: str = DEFAULT_PROFILE_NAME,
    platform: str = DEFAULT_PLATFORM,
    engine_parts: Sequence[str] = WIRING_ENGINE_PARTS,
    limits: Optional[Mapping[str, Any]] = None,
) -> TemporaryWiring:
    """Wire, for a brand, a profile under a temporary folder that loads the given modules and states the limits given, on an engine root and a home under the same folder, with `HOME` naming that home and `PATH` naming an empty folder of programs during the run, so wiring starts no program. A second call on the same folder keeps its engine root and rewrites the profile."""
    home = root / "home"
    home.mkdir(parents=True, exist_ok=True)
    engine = root / "engine"
    if not engine.exists():
        link_engine_parts(engine, engine_parts)
    stock = write_stock_profile(engine)
    profile = root / "profiles" / profile_name
    write_temporary_profile(profile, brand, modules, limits)
    programs = root / "programs"
    programs.mkdir(exist_ok=True)
    with mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home), "PATH": str(programs)}):
        result = wire_profile(str(profile), brand, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform=platform, environ=dict(os.environ))
    return TemporaryWiring(result, result.wired_folder, profile, engine, home)


# CORE - AMENDED SKILL WIRING ---------------------------------------------------------------- #


def write_skill_module(folder: Path, name: str, part: str) -> Path:
    """Write a module that hands one skill, whose body has one amendable part, and give its folder."""
    body = f"# Steps\n\n<!-- amendable: {part} -->\n{AMENDED_SKILL_BODY}\n<!-- /amendable -->\n"
    connectors = f"from lib.forms.skill import SKILL, build_skill\n\n\ndef hand_skill(context):\n    context.handoffs.hand(SKILL, build_skill({name!r}, 'A skill of a test.', {body!r}))\n\n\nHAND = [hand_skill]\n"
    write_json(folder / MODULE_FILE_NAME, {"name": folder.name, FEATURES_KEY: {"skill": True}})
    write_text(connectors_file_of(str(folder), "skill", "shared"), connectors)
    return folder


def wire_with_skill(root: Path, brand: str, module_folder: Path, target: str, part: str, *, brings_skill: bool = True) -> WireProfileResult:
    """Wire a temporary profile that loads a module, a fixture module with a skill named `target` that has an amendable part (left out when `brings_skill` is false), and the agent module of the brand."""
    modules = [LoadedModule(module_folder)]
    if brings_skill:
        modules.append(LoadedModule(write_skill_module(root / "fixtures" / "bakery-day", target, part)))
    modules.append(LoadedModule(agent_module_folder(brand)))
    return wire_temporary_profile(root / "profile", brand, modules).result


def wired_skill_text(result: WireProfileResult, target: str) -> str:
    """Read the one wired file of the skill `target`, failing when there is not exactly one."""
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
