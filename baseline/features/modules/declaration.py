"""Read the `module.json` of a folder into a module declaration: problems are collected as issues, never raised."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Dict, List, Mapping, Optional

from baseline.file_names import MODULE_FILE_NAME
from baseline.features.issues.issues import Issues, module_text
from baseline.features.modules.engine_version import Version, parse_version, same_breaking
from lib.documents.item import SCRIPTS_FOLDER
from lib.files.files import read_json_object_or_problem
from lib.names.names import is_inside, real_path, stays_inside

# TYPES ---------------------------------------------------------------- #


@dataclass
class ModuleDeclaration:
    """One module as its `module.json` declares it, its features in the order they are listed, each with whether it is on. A missing name is empty, and a missing `engine_version` is None."""

    folder: Path
    name: str = ""
    engine_version: Optional[Version] = None
    options: dict = field(default_factory=dict)
    features: Dict[str, bool] = field(default_factory=dict)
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
CONTENT_TYPE_TEXT_FIELDS = ("name", "path", "validator")

# The folder of a module that holds the code of each feature, as `features/<feature>/`.
FEATURES_FOLDER_NAME = "features"

# The key of a module's features in its `module.json`, and of the switches that a profile lays over them in the module's `options`.
FEATURES_KEY = "features"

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


def _content_type_problem(declaration: object, features: Dict[str, bool]) -> Optional[str]:
    """Return what is wrong with one content-type declaration, or None."""
    if not isinstance(declaration, dict):
        return "must be an object"
    for name in CONTENT_TYPE_TEXT_FIELDS:
        value = declaration.get(name)
        if not isinstance(value, str) or not value:
            return f"{name} is required and must be text"
    if FEATURE_KEY in declaration and declaration[FEATURE_KEY] not in tuple(features):
        return f"{FEATURE_KEY} must be one of the module's {FEATURES_KEY}"
    if not isinstance(declaration.get(ON_DEMAND_KEY, False), bool):
        return f"{ON_DEMAND_KEY} must be true or false"
    for name in ("path", "validator"):
        if not _inside_module(declaration[name]):
            return f"{name} must stay inside the module's folder"
    return None


def _read_content_types(data: dict, features: Dict[str, bool], source: str, issues: Issues) -> List[dict]:
    """Keep the valid content-type declarations, and report each other one and each repeated name."""
    declared = data.get("content_types", [])
    if not isinstance(declared, list):
        issues.add(source, "content_types must be a list")
        return []
    kept: List[dict] = []
    names = set()
    for position, declaration in enumerate(declared):
        problem = _content_type_problem(declaration, features)
        if problem is None and declaration["name"] in names:
            problem = f"content-type {declaration['name']} is declared twice"
        if problem:
            issues.add(f"{source} content_types[{position}]", problem)
            continue
        names.add(declaration["name"])
        kept.append(dict(declaration))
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
        engine_version=declared_version,
        options=dict(data.get("options", {})),
        features=features,
        content_types=_read_content_types(data, features, source, issues),
        scripts=_read_scripts(data, source, issues),
    )
