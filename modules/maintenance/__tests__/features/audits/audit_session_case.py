"""A temporary session for the tests of this module: an engine root with its version file and its own profile, the fixture modules copied in, a profile that loads some of them with an agent module and this module, and a wired folder with a places file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_agent_module, write_json, write_stock_profile, write_text
from baseline.features.creating.module import TEMPLATE_PARTS
from baseline.file_names import ENGINE_VERSION_FILE_NAME, ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, PLACES_PATH, PROFILE_FILE_NAME
from baseline.features.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import places_of
from lib.audits.file_name_literals import NAMES_FILE_LABEL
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
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "audits"
FIXTURE_NAMES = ("clean-module", "faulty-module", "notes-handler", "off-module")
BRAND = "brandx"

# The files of the engine that an audit reads: its version, its names of files, and the documents of its module template.
COPIED_ENGINE_FILES = (Path(ENGINE_VERSION_FILE_NAME), Path(NAMES_FILE_LABEL), Path(*TEMPLATE_PARTS, "MAINTENANCE.md"), Path(*TEMPLATE_PARTS, "README.md"))
PROFILE_NAME = "bakery"
# The time limit of one test file in the session, short enough that the fixture test that hangs goes over it at once.
TEST_TIMEOUT_SECONDS = 2
ENVS = {"OVEN_HEAT": "high", "SECRET_KEY": "kept"}
SECRET_ENVS = ["SECRET_KEY"]

# HELPERS ---------------------------------------------------------------- #


def switch_feature_off(load_order: Path, module: Path, feature: str) -> None:
    """Turn one feature of a listed module off in a load order."""
    order = json.loads(load_order.read_text(encoding="utf-8"))
    for entry in order["modules"]:
        if entry["path"] == str(module):
            entry["options"] = {"features": {feature: False}}
    load_order.write_text(json.dumps(order), encoding="utf-8")


# CORE - SESSION ---------------------------------------------------------------- #


def make_audit_session(loaded: Sequence[str], disabled: Sequence[str] = (), others: Sequence[Path] = ()) -> AuditSession:
    """Make the temporary session whose profile lists the named fixture modules, in order and turned off when named in `disabled`, then the modules of the folders in `others`, then the agent module of the brand, and then this module."""
    temporary = tempfile.TemporaryDirectory()
    root = Path(os.path.realpath(temporary.name))
    home = root / "home"
    home.mkdir()
    engine = root / "engine"
    engine.mkdir()
    write_stock_profile(engine)
    for relative in COPIED_ENGINE_FILES:
        (engine / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ENGINE_SOURCE_ROOT / relative, engine / relative)
    modules = {name: root / "modules" / name for name in FIXTURE_NAMES}
    for name, folder in modules.items():
        shutil.copytree(FIXTURES / name, folder, ignore=shutil.ignore_patterns("__pycache__"))
    folders: Dict[str, Path] = {path_key(modules[name]): modules[name] for name in loaded}
    folders.update({path_key(folder): folder for folder in others})
    agent = write_agent_module(root / "modules", BRAND)
    folders[path_key(agent)] = agent
    folders[path_key(MODULE_FOLDER)] = MODULE_FOLDER
    profile = root / "profiles" / PROFILE_NAME
    write_json(profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME})
    entries: List[dict] = [{"path": str(folder), **({"options": {"test_timeout_seconds": TEST_TIMEOUT_SECONDS}} if folder == MODULE_FOLDER else {})} for folder in folders.values()]
    off = {str(modules[name]) for name in disabled}
    entries = [{**entry, "enabled": False} if entry["path"] in off else entry for entry in entries]
    write_json(profile / LOAD_ORDER_FILE_NAME, {"modules": entries})
    write_json(profile / LOCAL_FOLDER_NAME / ENVS_FILE_NAME, {"envs": ENVS, "secret_envs": SECRET_ENVS})
    wired = root / "wired"
    write_text(wired / PLACES_PATH, render_json_object(places_of(profile, engine, folders).to_dict()))
    environ = {
        BRAND_VARIABLE: BRAND,
        ENGINE_ROOT_VARIABLE: str(engine),
        MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER),
        "HOME": str(home),
        "PATH": os.environ.get("PATH", ""),
        PROFILE_FOLDER_VARIABLE: str(profile),
        WIRED_FOLDER_VARIABLE: str(wired),
    }
    return AuditSession(temporary, root, modules, environ, wired)
