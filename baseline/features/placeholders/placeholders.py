"""The content step that fills `{{INCLUDE:<path>#<heading>}}`, `{{ENV:<name>}}`, `{{SCRIPT:<name>}}`, and `{{FILE:<path>}}` in a text, looking for a file in the text's item first and then in its module, or for a shared document in the folder `~shared` beside the item, and that reports a `{{SKILL:<name>}}` that names no skill. A placeholder inside a code fence is literal text, and one that cannot be filled stays as written, with a wiring issue. An env that has no value on this machine is filled with a text that says so."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from baseline.features.modules.declaration import is_startable_path, off_feature_of
from baseline.file_names import ENVS_KEY, MODULE_FILE_NAME
from lib.documents.fences import fenced_spans, is_fenced
from lib.documents.headings import section_text
from lib.documents.item import SCRIPTS_FOLDER, SHARED_FOLDER, shared_folder_of
from lib.names.names import is_inside, stays_inside
from lib.runs.runs import run_line

# TYPES ---------------------------------------------------------------- #

# What a placeholder becomes, or None when it stays as written, with the problem of filling it, or an empty text.
Filled = Tuple[Optional[str], str]

# CONSTANTS ---------------------------------------------------------------- #

INCLUDE_PATTERN = re.compile(r"\{\{INCLUDE:([^{}#\s]+)(?:#([^{}]+))?\}\}")
ENV_PATTERN = re.compile(r"\{\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}\}")
SCRIPT_PATTERN = re.compile(r"\{\{SCRIPT:([^{}\s]+)\}\}")
FILE_PATTERN = re.compile(r"\{\{FILE:([^{}\s]+)\}\}")
SKILL_PATTERN = re.compile(r"\{\{SKILL:([^{}\s]+)\}\}")

# What the placeholder of an env without a value becomes in a text.
NO_VALUE_TEXT = "not on this machine"

# HELPERS ---------------------------------------------------------------- #


def replace_unfenced(text: str, pattern: "re.Pattern[str]", replace: Callable[["re.Match[str]"], Optional[str]]) -> str:
    """Replace each match of a pattern that lies outside the text's code fences by what `replace` gives, a match it gives None for staying as written."""
    if not pattern.search(text):
        return text
    fenced = fenced_spans(text)

    def fill(match: "re.Match[str]") -> str:
        """Give what one match becomes."""
        filled = None if is_fenced(fenced, match.start()) else replace(match)
        return match.group(0) if filled is None else filled

    return pattern.sub(fill, text)


def _module_of(facts):
    """Give the loaded module that brings a text."""
    return next(module for module in facts.context.modules if module.key == facts.module)


def _file_of(relative: str, facts) -> Tuple[Optional[Path], str]:
    """Find the file that a path names, giving the file or the problem: a shared document beside the text's item for a path into `~shared`, else a file in the item, when the text has one, or in its module."""
    if not stays_inside(relative):
        return None, "must stay inside its item or its module"
    module_folder = _module_of(facts).folder
    top, _separator, document = relative.partition("/")
    if top == SHARED_FOLDER:
        places = [Path(shared_folder_of(facts.folder)) / document] if facts.folder and document else []
        missing = f"is not a file of the folder {SHARED_FOLDER} beside its item"
    else:
        places = [Path(folder) / relative for folder in (facts.folder, module_folder) if folder]
        missing = "is not a file of its item or its module"
    for path in places:
        if path.is_file():
            return (path, "") if is_inside(path, module_folder) else (None, "must stay inside its item or its module")
    return None, missing


# CORE - FILLING ---------------------------------------------------------------- #


def _include(match: "re.Match[str]", facts) -> Filled:
    """Give the section of a document that an include names."""
    relative, heading = match.groups()
    label = f"the include {relative}#{heading}" if heading else f"the include {relative}"
    path, problem = _file_of(relative, facts)
    if path is None:
        return None, f"{label} {problem}"
    try:
        section = section_text(path.read_text(encoding="utf-8-sig"), heading)
    except (OSError, UnicodeDecodeError) as error:
        return None, f"{label} cannot be read: {error}"
    if section is None:
        return None, f"{label} has no such heading"
    fenced = fenced_spans(section)
    if any(not is_fenced(fenced, inner.start()) for inner in INCLUDE_PATTERN.finditer(section)):
        return None, f"{label} holds an include, which is not filled inside an included section"
    return section, ""


def env_in_text(name: str, envs) -> Tuple[Optional[str], List[str]]:
    """Give what the placeholder of an env becomes in a text that an agent reads, or None for a secret, which stays as written, with each problem of using it there."""
    if envs.is_secret(name):
        return None, [f"the env {name} is a secret and is never filled in"]
    value = envs.text_of(name)
    problems = [] if envs.is_listed(name) else [f"the env {name} is listed in {ENVS_KEY} of no loaded module's {MODULE_FILE_NAME}"]
    if value is None:
        problems.append(f"the env {name} is not set for this profile")
    return value or NO_VALUE_TEXT, problems


def _env(match: "re.Match[str]", facts) -> Filled:
    """Give the value of an env. A secret env is never filled."""
    text, problems = env_in_text(match.group(1), facts.context.envs)
    return text, "; ".join(problems)


def _script(match: "re.Match[str]", facts) -> Filled:
    """Give the line that starts a script through the engine's entry script: the Python file of that name in the `scripts/` folder of the text's item, else the script of that name in its module's `module.json`."""
    name, module = match.group(1), _module_of(facts)
    in_item = Path(facts.folder or "", SCRIPTS_FOLDER, f"{name}.py")
    if facts.folder and stays_inside(name) and in_item.is_file():
        # Both paths resolved, so that a link to the module is no step out of it.
        script = Path(os.path.relpath(os.path.realpath(in_item), os.path.realpath(module.folder))).as_posix()
        if not is_startable_path(module.folder, script):
            return None, f"the script {name} of its item is no file in a {SCRIPTS_FOLDER}/ folder of its module"
    elif name in module.scripts:
        script = name
    else:
        return None, f"the script {name} is neither {SCRIPTS_FOLDER}/{name}.py of its item nor a script of its module's {MODULE_FILE_NAME}"
    feature = off_feature_of(module.scripts.get(script, script), module.features)
    if feature:
        return None, f"the script {name} belongs to the feature {feature}, which is off"
    return run_line(facts.context.places.engine_root, facts.context.wired_folder, module.folder, script), ""


def _file(match: "re.Match[str]", facts) -> Filled:
    """Give the absolute path of a file, with `/` between its parts, which every shell reads."""
    path, problem = _file_of(match.group(1), facts)
    return (path.as_posix(), "") if path is not None else (None, f"the file {match.group(1)} {problem}")


def _skill(match: "re.Match[str]", facts) -> Filled:
    """Leave the name of a skill for the wiring of the agent's brand to write, or say that there is no such skill."""
    name = match.group(1)
    return None, "" if name in facts.skills else f"names the skill {name}, which no loaded module brings"


# The includes come first, so that the other placeholders of an included section are filled too.
FILLED_IN_ORDER = ((INCLUDE_PATTERN, _include), (ENV_PATTERN, _env), (SCRIPT_PATTERN, _script), (FILE_PATTERN, _file), (SKILL_PATTERN, _skill))


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def fill_placeholders(text: str, facts, issues) -> str:
    """Fill each placeholder of a text but the names of skills, and report each one that cannot be filled."""
    for pattern, value_of in FILLED_IN_ORDER:

        def replace(match: "re.Match[str]") -> Optional[str]:
            """Give what one placeholder becomes, reporting its problem."""
            filled, problem = value_of(match, facts)
            if problem:
                issues.add(facts.source, problem)
            return filled

        text = replace_unfenced(text, pattern, replace)
    return text


def write_skill_names(text: str, facts, written: Callable[[str], str]) -> str:
    """Write each `{{SKILL:<name>}}` that names a skill as `written` gives it from the name, for the content step of an agent's brand."""
    return replace_unfenced(text, SKILL_PATTERN, lambda match: written(match.group(1)) if match.group(1) in facts.skills else None)
