"""forms.py: compute the forms of the engine's modules, and compare them with the forms recorded with the engine's version.

The form of a value is its type name, and the form of an object is the form of each of its keys. The computed forms are the `options` and the `content_types` of each module in the engine's `modules/`. The file `version-forms.json` at the engine's root records them with the version.
Without `--write` it prints one line for each difference, as `added <path>: <type>`, `removed <path>`, or `changed <path>: <old type> to <new type>`, and exits 1 when the forms differ while the breaking and added numbers of the version are the recorded ones, and 0 otherwise. With `--write` it records the computed forms with the current version. The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script. Exit 2 when a file cannot be read.

Usage: run.sh run <entry name> forms [--root <engine folder>] [--write]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, MODULES_FOLDER_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.modules.engine_version import parse_version, read_engine_version
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.files import read_json_object, render_json_object, write_whole

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "forms"
FORMS_FILE_NAME = "version-forms.json"
OPTIONS_KEY = "options"
CONTENT_TYPES_KEY = "content_types"
EMPTY_OBJECT_FORM = "object"

# HELPERS ---------------------------------------------------------------- #


def describe(value: object) -> Any:
    """Give the form of a value: the form of each key of an object, else the name of its type."""
    if isinstance(value, dict):
        return {key: describe(member) for key, member in sorted(value.items())}
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    return type(value).__name__


def module_declarations(root: Path) -> Dict[str, dict]:
    """Read the `module.json` of each module in the engine's `modules/`, by folder name, in name order."""
    folder = Path(root) / MODULES_FOLDER_NAME
    paths = sorted(folder.glob(f"*/{MODULE_FILE_NAME}")) if folder.is_dir() else []
    return {path.parent.name: read_json_object(path) for path in paths}


def content_type_forms(declaration: dict) -> Dict[str, Any]:
    """Describe each content-type that a declaration states, by its name."""
    stated = declaration.get(CONTENT_TYPES_KEY)
    entries = stated if isinstance(stated, list) else []
    return {str(entry.get("name")): describe(entry) for entry in entries if isinstance(entry, dict)}


def flatten(form: Any, prefix: str = "") -> Dict[str, str]:
    """Give each leaf of a form under its dotted path, an empty object being a leaf."""
    if isinstance(form, dict) and form:
        leaves: Dict[str, str] = {}
        for key, member in form.items():
            leaves.update(flatten(member, f"{prefix}.{key}" if prefix else key))
        return leaves
    return {prefix: EMPTY_OBJECT_FORM if isinstance(form, dict) else form}


# CORE - VERSION FORMS ---------------------------------------------------------------- #


def engine_root_of(given: Optional[str], environ: Mapping[str, str]) -> Path:
    """Give the engine to work on: the one given, else the session's engine root, else the engine that runs the script."""
    return Path(given or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT)


def compute_forms(root: Path) -> Dict[str, Any]:
    """Compute the forms of the options and of the content-types of each module, leaving out a module with none."""
    declarations = module_declarations(root)
    options = {name: describe(declaration.get(OPTIONS_KEY, {})) for name, declaration in declarations.items()}
    content_types = {name: content_type_forms(declaration) for name, declaration in declarations.items()}
    return {
        OPTIONS_KEY: {name: form for name, form in options.items() if form},
        CONTENT_TYPES_KEY: {name: form for name, form in content_types.items() if form},
    }


def read_recorded(root: Path) -> Optional[Dict[str, Any]]:
    """Read the recorded `{"version", "forms"}`, or None when nothing is recorded yet."""
    path = Path(root) / FORMS_FILE_NAME
    return read_json_object(path) if path.is_file() else None


def record_forms(root: Path) -> None:
    """Record the computed forms with the current version."""
    version = read_engine_version(str(root))
    write_whole(Path(root) / FORMS_FILE_NAME, render_json_object({"version": str(version), "forms": compute_forms(root)}))


def differences(recorded_forms: Dict[str, Any], computed_forms: Dict[str, Any]) -> List[str]:
    """List what differs between two forms as `added`, `removed`, and `changed` lines, each naming a dotted path."""
    before, after = flatten(recorded_forms), flatten(computed_forms)
    lines = []
    for path in sorted(set(before) | set(after)):
        if path not in before:
            lines.append(f"added {path}: {after[path]}")
        elif path not in after:
            lines.append(f"removed {path}")
        elif before[path] != after[path]:
            lines.append(f"changed {path}: {before[path]} to {after[path]}")
    return lines


def changed_forms(root: Path) -> List[str]:
    """List what changed in form since the recorded forms: none when nothing is recorded."""
    recorded = read_recorded(root)
    if recorded is None:
        return []
    return differences(recorded.get("forms", {}), compute_forms(root))


def unreleased_differences(root: Path) -> List[str]:
    """List the differences of the forms that the current version does not allow: none when nothing is recorded, or when the version has another breaking or added number than the recorded one."""
    recorded = read_recorded(root)
    if recorded is None:
        return []
    current = read_engine_version(str(root))
    recorded_version = parse_version(recorded.get("version"))
    if (current.breaking, current.added) != (recorded_version.breaking, recorded_version.added):
        return []
    return differences(recorded.get("forms", {}), compute_forms(root))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Compare the engine's forms with the recorded forms, or record them.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--write", action="store_true", help="record the computed forms with the current version")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Check the forms, or record them with `--write`, and give the exit code."""
    arguments = parse_arguments(argv)
    root = engine_root_of(arguments.root, os.environ if environ is None else environ)
    try:
        if arguments.write:
            record_forms(root)
            return 0
        lines = unreleased_differences(root)
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    for line in lines:
        print(line)
    return FAILURE_EXIT_CODE if lines else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
