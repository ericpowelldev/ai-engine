"""The audit `option_owners`: each line of a feature's code that reads an option which the module's declaration holds under another feature. An option sits under the feature that owns it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import MODULE_FILE_NAME

from .findings import Finding
from .files import relative_name
from .python_code import KEY_METHODS, last_name, named_constants, parse_python, value_of
from .python_scopes import shared_constants
from .size_caps import scopes_with_values

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "option_owners"

# The name of an object that holds options, and of a constant that holds the name of one.
OPTIONS_NAME = re.compile(r"(?:^|_)(?:config|configuration|options|settings)(?:_|$)", re.IGNORECASE)
OPTION_CONSTANT = re.compile(r"(?:^|_)OPTIONS?(?:_|$)")

MESSAGE = f"the feature {{feature}} reads the option {{name}}, which {MODULE_FILE_NAME} holds under {{owners}}"

# HELPERS ---------------------------------------------------------------- #


def option_owners(options: Mapping[str, Any], features: Sequence[str]) -> Dict[str, Set[str]]:
    """Give the features under which a declaration holds each option, by the option's name. A group that no feature has the name of belongs to the whole module."""
    found: Dict[str, Set[str]] = {}
    for feature in features:
        group = options.get(feature)
        for name in group if isinstance(group, dict) else ():
            found.setdefault(name, set()).add(feature)
    return found


def names_options(node: ast.AST, assigned: Mapping[str, ast.AST]) -> bool:
    """Tell whether an expression is or comes from an object that is named for options, itself or by the name that holds it."""
    held = assigned.get(node.id) if isinstance(node, ast.Name) else None
    return any(OPTIONS_NAME.search(last_name(part)) for part in (*ast.walk(node), *(ast.walk(held) if isinstance(held, (ast.Attribute, ast.Subscript)) else ())))


def read_keys(nodes: Sequence[ast.AST], assigned: Mapping[str, ast.AST]) -> Iterator[ast.AST]:
    """Give the key of each read of an object of options: by its key, by a method, or by a function that takes the object and the key. A constant named for an option is a key wherever it stands."""
    for node in nodes:
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and names_options(node.value, assigned):
            yield node.slice
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in KEY_METHODS and names_options(node.func.value, assigned):
            yield from node.args[:1]
        elif isinstance(node, ast.Call) and any(names_options(argument, assigned) for argument in node.args):
            yield from (argument for argument in node.args if isinstance(argument, (ast.Constant, ast.Name)))
        elif isinstance(node, (ast.Attribute, ast.Name)) and isinstance(node.ctx, ast.Load) and OPTION_CONSTANT.search(last_name(node)):
            yield node


# CORE - OPTION OWNERS ---------------------------------------------------------------- #


def option_owner_findings(files: Sequence[Path], folder: Path, options: Mapping[str, Any], features: Sequence[str], library: Sequence[Path]) -> List[Finding]:
    """Report each line of a feature's Python files that reads an option of another feature, by the options and the features that the declaration states, with the constants of the files and of the engine's library, and each path relative to the folder."""
    owners = option_owners(options, features)
    shared = shared_constants([*files, *library])
    findings: Set[Tuple[str, int, str]] = set()
    for path in map(Path, files):
        parts = path.relative_to(folder).parts
        feature = parts[1] if len(parts) > 2 and parts[0] == FEATURES_FOLDER_NAME else ""
        if feature not in features:
            continue
        tree = parse_python(path)
        constants = {**shared, **named_constants(tree)}
        for key in (key for nodes, assigned in scopes_with_values(tree) for key in read_keys(nodes, assigned)):
            name = value_of(key, constants)
            if isinstance(name, str) and name in owners and feature not in owners[name]:
                findings.add((relative_name(folder, path), key.lineno, MESSAGE.format(feature=feature, name=name, owners=" and ".join(sorted(owners[name])))))
    return [Finding(AUDIT_NAME, *found) for found in sorted(findings)]
