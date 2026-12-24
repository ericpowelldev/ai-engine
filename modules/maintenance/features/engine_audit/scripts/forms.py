"""forms.py: compute the forms of the engine, and compare them with the forms recorded with the engine's version.

The form of a value is its type name, and the form of an object is the form of each of its keys. The computed forms are the `options`, the `features`, and the `content_types` of the baseline and of each module in the engine's `modules/`, the `limits` of the engine's own profile, and each code form of `CODE_FORMS`: the fields of a class of the engine's code, each with the text of its type, or the texts that a constant of the engine's code is built from. The code is read as text and never run. The file `version-forms.json` at the engine's root records the forms with the version.
Without `--write` it prints one line for each difference, as `added <path>: <type>`, `removed <path>`, or `changed <path>: <old type> to <new type>`, and exits 1 when the forms differ while the breaking and added numbers of the version are the recorded ones, and 0 otherwise. With `--write` it records the computed forms with the current version. The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script. Exit 2 when a file cannot be read, or when a code form is not in its file in the form that `CODE_FORMS` names.

Usage: engine.py run <module path> forms [--root <engine folder>] [--write]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import ast
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import script_engine_root
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.modules.engine_version import parse_version, read_engine_version
from baseline.file_names import BASELINE_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PROFILE_LIMITS_KEY
from lib.files.files import read_json_object, render_json_object, write_whole

from ...audits.declared import stock_limits_of

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "forms"
FORMS_FILE_NAME = "version-forms.json"
OPTIONS_KEY = "options"
CONTENT_TYPES_KEY = "content_types"
EMPTY_OBJECT_FORM = "object"
CLASS_FIELDS = "class_fields"
CONSTANT_TEXTS = "constant_texts"
TEXT_FORM = "text"
CODE_FORMS = (
    ("configuration", "baseline/features/profiles/configuration.py", CONSTANT_TEXTS, "CONFIGURATION_FIELDS"),
    ("context", "baseline/features/wiring/session_context.py", CLASS_FIELDS, "SessionContext"),
    ("entry_documents", "lib/documents/item.py", CONSTANT_TEXTS, "DOCUMENTS_FIELD"),
    ("handed", "lib/forms/handed.py", CONSTANT_TEXTS, "MODULE_FOLDER_FIELD"),
    ("module", "baseline/features/modules/declaration.py", CLASS_FIELDS, "ModuleDeclaration"),
    ("profile", "baseline/features/profiles/profile_file.py", CONSTANT_TEXTS, "PROFILE_FIELDS"),
    ("skill", "baseline/features/content/collect.py", CLASS_FIELDS, "Skill"),
    ("triggered_by", "lib/forms/skill.py", CONSTANT_TEXTS, "TRIGGERED_BY_VALUES"),
)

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
    """Read the `module.json` of the baseline, then of each module in the engine's `modules/` in name order, by folder name."""
    baseline = Path(root) / BASELINE_FOLDER_NAME / MODULE_FILE_NAME
    paths = [baseline] if baseline.is_file() else []
    folder = Path(root) / MODULES_FOLDER_NAME
    paths += sorted(folder.glob(f"*/{MODULE_FILE_NAME}")) if folder.is_dir() else []
    return {path.parent.name: read_json_object(path) for path in paths}


def content_type_forms(declaration: dict) -> Dict[str, Any]:
    """Describe each content-type that a declaration states, by its name."""
    stated = declaration.get(CONTENT_TYPES_KEY)
    named = stated if isinstance(stated, dict) else {}
    return {name: describe(entry) for name, entry in named.items() if isinstance(entry, dict)}


def flatten(form: Any, prefix: str = "") -> Dict[str, str]:
    """Give each leaf of a form under its dotted path, an empty object being a leaf."""
    if isinstance(form, dict) and form:
        leaves: Dict[str, str] = {}
        for key, member in form.items():
            leaves.update(flatten(member, f"{prefix}.{key}" if prefix else key))
        return leaves
    return {prefix: EMPTY_OBJECT_FORM if isinstance(form, dict) else form}


def module_level_values(tree: ast.Module) -> Dict[str, ast.expr]:
    """Give the value of each assignment to one name at the top of a file, by the name."""
    values: Dict[str, ast.expr] = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            values[statement.targets[0].id] = statement.value
        elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name) and statement.value is not None:
            values[statement.target.id] = statement.value
    return values


def imported_names(tree: ast.Module) -> Dict[str, Tuple[str, str]]:
    """Give, for each name that a file imports from a module by its full name, that module and the name it has there."""
    return {alias.asname or alias.name: (statement.module, alias.name) for statement in tree.body if isinstance(statement, ast.ImportFrom) and statement.module and not statement.level for alias in statement.names}


def parse_file(path: Path, where: str) -> ast.Module:
    """Parse a Python file, raising ValueError for one that cannot be read as code."""
    try:
        return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as error:
        raise ValueError(f"{where} cannot be read: {error.msg}") from error


def texts_of(node: ast.expr, root: Path, tree: ast.Module, where: str) -> List[str]:
    """Give the texts that a constant of a parsed file is built from, following each name to its value, in the same file or in the file under the engine's root that it is imported from."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return [text for member in node.elts for text in texts_of(member, root, tree, where)]
    if isinstance(node, ast.Name):
        values, imports = module_level_values(tree), imported_names(tree)
        if node.id in values:
            return texts_of(values[node.id], root, tree, where)
        if node.id in imports:
            module, name = imports[node.id]
            path = Path(root).joinpath(*module.split(".")).with_suffix(".py")
            source = parse_file(path, where) if path.is_file() else None
            if source is not None:
                return texts_of(ast.Name(id=name), root, source, where)
    raise ValueError(f"{where} is not built from texts of the engine's files")


def class_fields(tree: ast.Module, symbol: str, where: str) -> Dict[str, str]:
    """Give each annotated field of a class at the top of a file with the text of its type, in name order."""
    for statement in tree.body:
        if isinstance(statement, ast.ClassDef) and statement.name == symbol:
            fields = {member.target.id: ast.unparse(member.annotation) for member in statement.body if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name)}
            return dict(sorted(fields.items()))
    raise ValueError(f"{where} is not a class of the file")


def code_form(root: Path, relative_path: str, kind: str, symbol: str) -> Optional[Dict[str, str]]:
    """Read one code form from its file under the engine's root: None when the file is missing."""
    path = Path(root) / relative_path
    if not path.is_file():
        return None
    where = f"{relative_path}: {symbol}"
    tree = parse_file(path, where)
    if kind == CLASS_FIELDS:
        return class_fields(tree, symbol, where)
    values = module_level_values(tree)
    if symbol not in values:
        raise ValueError(f"{where} is not a constant of the file")
    return {text: TEXT_FORM for text in sorted(texts_of(values[symbol], root, tree, where))}


# CORE - VERSION FORMS ---------------------------------------------------------------- #


def engine_root_of(given: Optional[str], environ: Mapping[str, str]) -> Path:
    """Give the engine to work on: the one given, else the session's engine root, else the engine that runs the script."""
    return Path(script_engine_root(environ, given))


def compute_forms(root: Path) -> Dict[str, Any]:
    """Compute the forms of the options, the features, and the content-types of each module, leaving out a module with none, of the limits of the engine's own profile when it states some, and of each code form whose file is there."""
    declarations = module_declarations(root)
    options = {name: describe(declaration.get(OPTIONS_KEY, {})) for name, declaration in declarations.items()}
    features = {name: describe(declaration.get(FEATURES_KEY, {})) for name, declaration in declarations.items()}
    content_types = {name: content_type_forms(declaration) for name, declaration in declarations.items()}
    computed: Dict[str, Any] = {
        OPTIONS_KEY: {name: form for name, form in options.items() if form},
        CONTENT_TYPES_KEY: {name: form for name, form in content_types.items() if form},
        FEATURES_KEY: {name: form for name, form in features.items() if form},
    }
    limits = stock_limits_of(root)
    if limits:
        computed[PROFILE_LIMITS_KEY] = describe(limits)
    for name, relative_path, kind, symbol in CODE_FORMS:
        form = code_form(root, relative_path, kind, symbol)
        if form is not None:
            computed[name] = form
    return computed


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


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Compare the engine's forms with the recorded forms, or record them.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--write", action="store_true", help="record the computed forms with the current version")
    return parser.parse_args(list(argv))


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Check the forms, or record them with `--write`, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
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
    raise SystemExit(main())
