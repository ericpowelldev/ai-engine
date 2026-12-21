"""Read the `module.json` of a folder into a module declaration: problems are collected as issues, never raised."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional

from baseline.file_names import MODULE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.modules.engine_version import Version, parse_version, same_breaking
from lib.files.files import NotAnObjectError, read_json_object

# TYPES ---------------------------------------------------------------- #


@dataclass
class ModuleDeclaration:
    """One module as its `module.json` declares it. A missing name is empty, and a missing `engine_version` is None."""

    folder: Path
    name: str = ""
    engine_version: Optional[Version] = None
    options: dict = field(default_factory=dict)
    content_types: List[dict] = field(default_factory=list)
    scripts: Dict[str, str] = field(default_factory=dict)


# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE_TEXT_FIELDS = ("name", "path", "validator")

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


def _read_object(path: Path) -> "tuple[Optional[dict], Optional[str]]":
    """Read the declaration file, giving the object or a problem text."""
    try:
        return read_json_object(path), None
    except NotAnObjectError:
        return None, f"{path.name} does not hold an object"
    except (OSError, ValueError) as error:
        return None, f"cannot read {path.name}: {error}"


def _content_type_problem(declaration: object) -> Optional[str]:
    """Return what is wrong with one content-type declaration, or None."""
    if not isinstance(declaration, dict):
        return "must be an object"
    for name in CONTENT_TYPE_TEXT_FIELDS:
        value = declaration.get(name)
        if not isinstance(value, str) or not value:
            return f"{name} is required and must be text"
    if "on_demand" in declaration and not isinstance(declaration["on_demand"], bool):
        return "on_demand must be true or false"
    for name in ("path", "validator"):
        if not _inside_module(declaration[name]):
            return f"{name} must stay inside the module's folder"
    return None


def _read_content_types(data: dict, source: str, issues: Issues) -> List[dict]:
    """Keep the valid content-type declarations, and report each other one and each repeated name."""
    declared = data.get("content_types", [])
    if not isinstance(declared, list):
        issues.add(source, "content_types must be a list")
        return []
    kept: List[dict] = []
    names = set()
    for position, declaration in enumerate(declared):
        problem = _content_type_problem(declaration)
        if problem is None and declaration["name"] in names:
            problem = f"content-type {declaration['name']} is declared twice"
        if problem:
            issues.add(f"{source} content_types[{position}]", problem)
            continue
        names.add(declaration["name"])
        kept.append(dict(declaration))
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


# CORE - DECLARATION ---------------------------------------------------------------- #


def read_declaration(folder: Path, engine_version: Version, issues: Issues) -> Optional[ModuleDeclaration]:
    """Read `module.json` of a folder, or report why not and return None. Another breaking version of the engine is only a warning."""
    folder = Path(folder)
    data, problem = _read_object(folder / MODULE_FILE_NAME)
    if data is None:
        issues.add(f"module {folder.name}", problem)
        return None
    name = data.get("name", "")
    source = f"module {name if isinstance(name, str) and name else folder.name}"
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
    if failed:
        return None
    if declared_version is not None and not same_breaking(declared_version, engine_version):
        issues.add(source, f"written for engine {declared_version}, but the engine is {engine_version}")
    return ModuleDeclaration(
        folder=folder,
        name=name,
        engine_version=declared_version,
        options=dict(data.get("options", {})),
        content_types=_read_content_types(data, source, issues),
        scripts=_read_scripts(data, source, issues),
    )
