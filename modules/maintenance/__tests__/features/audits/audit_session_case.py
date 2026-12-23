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

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, profile_parts, write_agent_module, write_json, write_stock_profile, write_text
from baseline.features.creating.module import TEMPLATE_PARTS
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_VERSION_FILE_NAME, ENV_FILE_NAME, ENVS_KEY, LOCAL_FOLDER_NAME, PLACES_PATH, PROFILE_CONFIGURATION_KEY, PROFILE_FILE_NAME, PROFILE_MODULES_KEY, SECRETS_KEY
from baseline.features.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

RULES_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits" / "rules"

file_name_literals = import_module_file(RULES_FOLDER / "file_name_literals.py")
names_file = import_module_file(RULES_FOLDER / "names_file.py")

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
COPIED_ENGINE_FILES = (Path(ENGINE_VERSION_FILE_NAME), Path(names_file.NAMES_FILE_LABEL), Path(*TEMPLATE_PARTS, "MAINTENANCE.md"), Path(*TEMPLATE_PARTS, "README.md"))
PROFILE_NAME = "bakery"
# The time limit of one test file in the session, short enough that the fixture test that hangs goes over it at once.
TEST_TIMEOUT_SECONDS = 2
ENVS = {"OVEN_HEAT": "high"}
SECRETS = {"SECRET_KEY": "kept"}

# HELPERS ---------------------------------------------------------------- #


def configure(profile_file: Path, module: Path, stated: dict) -> None:
    """Lay fields over what a profile file configures for a module that it names."""
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    name = next(name for name, path in profile[PROFILE_MODULES_KEY].items() if path == str(module))
    configuration = profile.setdefault(PROFILE_CONFIGURATION_KEY, {})
    configuration[name] = {**configuration.get(name, {}), **stated}
    profile_file.write_text(json.dumps(profile), encoding="utf-8")


def switch_feature_off(profile_file: Path, module: Path, feature: str) -> None:
    """Turn one feature of a named module off in a profile file."""
    configure(profile_file, module, {"features": {feature: False}})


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
    own_options = {"audits": {"test_timeout_seconds": TEST_TIMEOUT_SECONDS}}
    entries: List[dict] = [{"path": str(folder), **({"options": own_options} if folder == MODULE_FOLDER else {})} for folder in folders.values()]
    off = {str(modules[name]) for name in disabled}
    entries = [{**entry, "enabled": False} if entry["path"] in off else entry for entry in entries]
    write_json(profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME, **profile_parts(entries)})
    write_json(profile / LOCAL_FOLDER_NAME / ENV_FILE_NAME, {ENVS_KEY: ENVS, SECRETS_KEY: SECRETS})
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
