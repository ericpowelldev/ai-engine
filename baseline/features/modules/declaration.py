"""Read the `module.json` of a folder into a module declaration: problems are collected as issues, never raised."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Mapping, Optional

from baseline.features.issues.issues import Issues, module_text
from baseline.features.modules.engine_version import Version, parse_version, same_breaking
from baseline.file_names import MODULE_FILE_NAME
from lib.documents.item import SCRIPTS_FOLDER
from lib.files.files import read_json_object_or_problem
from lib.names.names import VARIABLE_NAME_PATTERN, is_inside, real_path, stays_inside

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class DeclaredEnv:
    """One env that a module needs: what it is, whether its value is a secret, and what setup fills it with, or an empty text."""

    description: str = ""
    secret: bool = False
    filled_with: str = ""


@dataclass
class ModuleDeclaration:
    """One module as its `module.json` declares it, its features in the order they are listed, each with whether it is on, its envs by name, and each content-type with its name and its defaults filled in. A missing name or description is empty, and a missing `engine_version` is None."""

    folder: Path
    name: str = ""
    description: str = ""
    engine_version: Optional[Version] = None
    features: Dict[str, bool] = field(default_factory=dict)
    options: dict = field(default_factory=dict)
    envs: Dict[str, DeclaredEnv] = field(default_factory=dict)
    content_types: List[dict] = field(default_factory=list)
    scripts: Dict[str, str] = field(default_factory=dict)

    @property
    def default_settings(self) -> dict:
        """Give the settings of the module before any load order: a copy of its options, with its features under `features` when it lists any."""
        settings = copy.deepcopy(self.options)
        if self.features:
            settings[FEATURES_KEY] = dict(self.features)
        return settings


# CONSTANTS ---------------------------------------------------------------- #

PYTHON_SUFFIX = ".py"
CONTENT_TYPE_TEXT_FIELDS = ("path", "validator")

# The fields of a `module.json`, in the order a module states them.
MODULE_FIELDS = ("name", "description", "engine_version", "features", "options", "envs", "content_types", "scripts")

# The folder of a module that holds the code of each feature, as `features/<feature>/`.
FEATURES_FOLDER_NAME = "features"

# Where a content-type's items and its feature's validator are when its declaration does not say.
DEFAULT_CONTENT_PATH = "content/{name}"
DEFAULT_VALIDATOR_PATH = FEATURES_FOLDER_NAME + "/{feature}/validate.py"

# The key of a module's features in its `module.json`, and of the switches that a profile lays over them.
FEATURES_KEY = "features"

# The value of an env's `filled_with` for the process folder that setup is given.
FILLED_WITH_PROCESS_FOLDER = "process_folder"

# The key that names the feature a content-type or an item belongs to.
FEATURE_KEY = "feature"

# The key of a content-type whose entries are each a skill that the agent loads by its name.
ON_DEMAND_KEY = "on_demand"

# A feature's name is its folder's, which Python imports.
FEATURE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")

# The one placeholder a script path may hold, which the runner fills with the session's brand.
BRAND_PLACEHOLDER = "{brand}"

# HELPERS ---------------------------------------------------------------- #


def _inside_module(relative: str) -> bool:
    """Tell whether a relative path stays inside its module's folder."""
    pure = PurePosixPath(relative.replace("\\", "/"))
    return bool(relative) and not pure.is_absolute() and ".." not in pure.parts


def _has_other_braces(relative: str) -> bool:
    """Tell whether a script path holds a brace that is not part of the brand placeholder."""
    rest = relative.replace(BRAND_PLACEHOLDER, "")
    return "{" in rest or "}" in rest


def _content_type_problem(declaration: Mapping[str, Any], features: Dict[str, bool]) -> Optional[str]:
    """Return what is wrong with one content-type, its defaults filled in, or None."""
    if FEATURE_KEY in declaration and declaration[FEATURE_KEY] not in tuple(features):
        return f"{FEATURE_KEY} must be one of the module's {FEATURES_KEY}"
    for name in CONTENT_TYPE_TEXT_FIELDS:
        value = declaration.get(name)
        if not isinstance(value, str) or not value:
            return f"{name} must be text" if name in declaration else f"{name} is required when no {FEATURE_KEY} is stated"
        if not _inside_module(value):
            return f"{name} must stay inside the module's folder"
    if not isinstance(declaration.get(ON_DEMAND_KEY, False), bool):
        return f"{ON_DEMAND_KEY} must be true or false"
    return None


def _with_defaults(name: str, declaration: dict) -> dict:
    """Give a content-type with its name, and with its default path and, when it states a feature, its default validator."""
    filled = {**declaration, "name": name}
    filled.setdefault("path", DEFAULT_CONTENT_PATH.format(name=name))
    if FEATURE_KEY in declaration:
        filled.setdefault("validator", DEFAULT_VALIDATOR_PATH.format(feature=declaration[FEATURE_KEY]))
    return filled


def _read_content_types(data: dict, features: Dict[str, bool], source: str, issues: Issues) -> List[dict]:
    """Keep the valid content-types, each with its name and its defaults filled in, and report each other one."""
    declared = data.get("content_types", {})
    if not isinstance(declared, dict):
        issues.add(source, "content_types must be an object")
        return []
    kept: List[dict] = []
    for name, declaration in declared.items():
        place = f"{source} content_types.{name}"
        if not isinstance(declaration, dict):
            issues.add(place, "must be an object")
            continue
        content_type = _with_defaults(name, declaration)
        problem = _content_type_problem(content_type, features) if name else "the name is empty"
        if problem:
            issues.add(place, problem)
        else:
            kept.append(content_type)
    return kept


def _read_description(data: dict, source: str, issues: Issues) -> str:
    """Read a `description`, which is empty when it is missing or not text (the last is reported)."""
    description = data.get("description", "")
    if isinstance(description, str):
        return description
    issues.add(source, "description must be text")
    return ""


def _read_filled_with(stated: dict, secret: bool, place: str, issues: Issues) -> str:
    """Read an env's `filled_with`, which is empty when it is missing, unknown, or stated for a secret (the last two are reported)."""
    if "filled_with" not in stated:
        return ""
    if stated["filled_with"] != FILLED_WITH_PROCESS_FOLDER:
        issues.add(place, f"filled_with must be {FILLED_WITH_PROCESS_FOLDER}, so it is ignored")
        return ""
    if secret:
        issues.add(place, "a secret is never filled in, so filled_with is ignored")
        return ""
    return FILLED_WITH_PROCESS_FOLDER


def _read_envs(data: dict, source: str, issues: Issues) -> Dict[str, DeclaredEnv]:
    """Keep the envs that are objects with a usable name, and report each other one. An env whose `secret` is not true or false counts as a secret, with an issue."""
    declared = data.get("envs", {})
    if not isinstance(declared, dict):
        issues.add(source, "envs must be an object")
        return {}
    kept: Dict[str, DeclaredEnv] = {}
    for name, stated in declared.items():
        place = f"{source} envs.{name}"
        if VARIABLE_NAME_PATTERN.match(name) is None:
            issues.add(place, "the name must be letters, digits, and underscores, not starting with a digit")
        elif not isinstance(stated, dict):
            issues.add(place, "must be an object")
        else:
            secret = stated.get("secret", False)
            if not isinstance(secret, bool):
                issues.add(place, "secret must be true or false, so the env counts as a secret")
            is_secret = secret is not False
            description = _read_description(stated, place, issues)
            kept[name] = DeclaredEnv(description, is_secret, _read_filled_with(stated, is_secret, place, issues))
    return kept


def _read_features(data: dict, source: str, issues: Issues) -> Dict[str, bool]:
    """Keep the features that have a usable name and are true or false, in the order listed, and report each other one."""
    declared = data.get(FEATURES_KEY, {})
    if not isinstance(declared, dict):
        issues.add(source, f"{FEATURES_KEY} must be an object")
        return {}
    kept: Dict[str, bool] = {}
    for name, on in declared.items():
        if FEATURE_NAME_PATTERN.match(name) is None:
            issues.add(f"{source} {FEATURES_KEY}.{name}", "the name must be lowercase letters, digits, and underscores, starting with a letter")
        elif not isinstance(on, bool):
            issues.add(f"{source} {FEATURES_KEY}.{name}", "must be true or false")
        else:
            kept[name] = on
    return kept


def _read_scripts(data: dict, source: str, issues: Issues) -> Dict[str, str]:
    """Keep the scripts that name a path inside the module's folder, which may hold the brand placeholder, and report each other one."""
    declared = data.get("scripts", {})
    if not isinstance(declared, dict):
        issues.add(source, "scripts must be an object")
        return {}
    kept: Dict[str, str] = {}
    for name, path in declared.items():
        if not isinstance(path, str) or not path:
            issues.add(f"{source} scripts.{name}", "the path is required and must be text")
        elif not _inside_module(path):
            issues.add(f"{source} scripts.{name}", "the path must stay inside the module's folder")
        elif _has_other_braces(path):
            issues.add(f"{source} scripts.{name}", f"the only placeholder a path may hold is {BRAND_PLACEHOLDER}")
        else:
            kept[name] = path
    return kept


def _read_version(data: dict, source: str, issues: Issues) -> "tuple[Optional[Version], bool]":
    """Parse `engine_version`, giving the version (or None) and whether it is usable."""
    if "engine_version" not in data:
        return None, True
    try:
        return parse_version(data["engine_version"]), True
    except ValueError as error:
        issues.add(source, f"engine_version is unusable: {error}")
        return None, False


# CORE - FEATURE OF A SCRIPT ---------------------------------------------------------------- #


def off_feature_of(script_path: str, features: Mapping[str, bool]) -> Optional[str]:
    """Give the feature whose folder a script's path in its module lies in, `features/<feature>/`, when that feature is off, or None. Any other path belongs to no feature."""
    parts = PurePosixPath(script_path.replace("\\", "/")).parts
    feature = parts[1] if len(parts) > 2 and parts[0] == FEATURES_FOLDER_NAME else None
    return feature if features.get(feature) is False else None


# CORE - STARTABLE PATH ---------------------------------------------------------------- #


def is_startable_path(module_folder: str, relative: str) -> bool:
    """Tell whether a path in a module's folder names a Python file that starts by its path: it stays inside the module, and both as written and once links are followed it lies in a `scripts/` folder."""
    path = os.path.join(module_folder, relative)
    if os.path.splitext(relative)[1] != PYTHON_SUFFIX or not stays_inside(relative) or not is_inside(path, module_folder, same_counts=False):
        return False
    real = os.path.relpath(real_path(path), real_path(module_folder))
    return all(SCRIPTS_FOLDER in Path(place).parent.parts for place in (relative, real))


# CORE - DECLARATION ---------------------------------------------------------------- #


def read_declaration(folder: Path, engine_version: Version, issues: Issues) -> Optional[ModuleDeclaration]:
    """Read `module.json` of a folder, or report why not and return None. Another breaking version of the engine is only a warning."""
    folder = Path(folder)
    data, problem = read_json_object_or_problem(folder / MODULE_FILE_NAME)
    if data is None:
        issues.add(f"module {module_text(folder, None)}", problem)
        return None
    name = data.get("name", "")
    source = f"module {module_text(folder, name if isinstance(name, str) and name else None)}"
    failed = False
    if not isinstance(name, str):
        issues.add(source, "name must be text")
        failed = True
    declared_version, version_usable = _read_version(data, source, issues)
    if not version_usable:
        failed = True
    if not isinstance(data.get("options", {}), dict):
        issues.add(source, "options must be an object")
        failed = True
    elif FEATURES_KEY in data.get("options", {}):
        issues.add(source, f"{FEATURES_KEY} is no option: list the features beside options")
        failed = True
    if failed:
        return None
    if declared_version is not None and not same_breaking(declared_version, engine_version):
        issues.add(source, f"written for engine {declared_version}, but the engine is {engine_version}")
    features = _read_features(data, source, issues)
    return ModuleDeclaration(
        folder=folder,
        name=name,
        description=_read_description(data, source, issues),
        engine_version=declared_version,
        features=features,
        options=dict(data.get("options", {})),
        envs=_read_envs(data, source, issues),
        content_types=_read_content_types(data, features, source, issues),
        scripts=_read_scripts(data, source, issues),
    )
