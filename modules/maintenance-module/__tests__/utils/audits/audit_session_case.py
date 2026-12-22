"""A temporary session for the tests of the audits and the links: an engine root with its version file and its own profile, the fixture modules copied in, a profile that loads some of them with an agent module and this module, and a wired folder with a places file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_agent_module, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, PLACES_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #


@dataclass
class AuditSession:
    """A temporary session: its root, the copied fixture modules by name, and the environment of a script run in it."""

    temporary: tempfile.TemporaryDirectory
    root: Path
    modules: Dict[str, Path]
    environ: Dict[str, str]
    wired: Path


# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "audits"
FIXTURE_NAMES = ("clean-module", "faulty-module", "notes-handler")
BRAND = "brandx"
PROFILE_NAME = "bakery"
# The time limit of one test file in the session, short enough that the fixture test that hangs goes over it at once.
TEST_TIMEOUT_SECONDS = 2
ENVS = {"OVEN_HEAT": "high", "SECRET_KEY": "kept"}
SECRET_ENVS = ["SECRET_KEY"]

# CORE - SESSION ---------------------------------------------------------------- #


def make_audit_session(loaded: Sequence[str]) -> AuditSession:
    """Make the temporary session whose profile loads the named fixture modules, in order, then the agent module of the brand, and then this module."""
    temporary = tempfile.TemporaryDirectory()
    root = Path(os.path.realpath(temporary.name))
    home = root / "home"
    home.mkdir()
    engine = root / "engine"
    engine.mkdir()
    shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, engine / ENGINE_VERSION_FILE_NAME)
    write_stock_profile(engine)
    modules = {name: root / "modules" / name for name in FIXTURE_NAMES}
    for name, folder in modules.items():
        shutil.copytree(FIXTURES / name, folder, ignore=shutil.ignore_patterns("__pycache__"))
    folders: Dict[str, Path] = {path_key(modules[name]): modules[name] for name in loaded}
    agent = write_agent_module(root / "modules", BRAND)
    folders[path_key(agent)] = agent
    folders[path_key(MODULE_FOLDER)] = MODULE_FOLDER
    profile = root / "profiles" / PROFILE_NAME
    write_json(profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME})
    entries: List[dict] = [{"path": str(folder), **({"options": {"test_timeout_seconds": TEST_TIMEOUT_SECONDS}} if folder == MODULE_FOLDER else {})} for folder in folders.values()]
    write_json(profile / LOAD_ORDER_FILE_NAME, {"modules": entries})
    write_json(profile / LOCAL_FOLDER_NAME / ENVS_FILE_NAME, {"envs": ENVS, "secret_envs": SECRET_ENVS})
    wired = root / "wired"
    write_text(wired / PLACES_FILE_NAME, render_json_object(places_of(profile, engine, folders).to_dict()))
    environ = {
        ENGINE_ROOT_VARIABLE: str(engine),
        MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER),
        "HOME": str(home),
        "PATH": os.environ.get("PATH", ""),
        PROFILE_FOLDER_VARIABLE: str(profile),
        WIRED_FOLDER_VARIABLE: str(wired),
    }
    return AuditSession(temporary, root, modules, environ, wired)
