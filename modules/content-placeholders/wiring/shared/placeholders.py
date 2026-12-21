"""The content step of the fill stage: fills `{{INCLUDE:<path>#<heading>}}`, `{{ENV:<name>}}`, `{{SCRIPT:<name>}}`, and `{{UTIL:<path>}}` in a text. A placeholder inside a code fence is literal text, and one that cannot be filled stays as written, with a wiring issue."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Optional, Tuple

from lib.documents.fences import fenced_spans, is_fenced
from lib.documents.headings import section_text
from lib.names.names import stays_inside
from lib.runs.runs import run_line

from .module_file import module_field

# CONSTANTS ---------------------------------------------------------------- #

INCLUDE_PATTERN = re.compile(r"\{\{INCLUDE:([^{}#\s]+)(?:#([^{}]+))?\}\}")
ENV_PATTERN = re.compile(r"\{\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}\}")
SCRIPT_PATTERN = re.compile(r"\{\{SCRIPT:([^{}\s]+)\}\}")
UTIL_PATTERN = re.compile(r"\{\{UTIL:([^{}\s]+)\}\}")
SCRIPTS_FIELD = "scripts"
UTILS_FOLDER_NAME = "utils"

# HELPERS ---------------------------------------------------------------- #


def replace_unfenced(text: str, pattern: "re.Pattern[str]", replace: Callable[["re.Match[str]"], Optional[str]]) -> str:
    """Replace each match of a pattern that lies outside the text's code fences by what `replace` gives, a match it gives None for staying as written."""
    if not pattern.search(text):
        return text
    fenced = fenced_spans(text)
    pieces = []
    position = 0
    for match in pattern.finditer(text):
        if is_fenced(fenced, match.start()):
            continue
        filled = replace(match)
        if filled is None:
            continue
        pieces.append(text[position : match.start()])
        pieces.append(filled)
        position = match.end()
    pieces.append(text[position:])
    return "".join(pieces)


def read_section(relative: str, heading: Optional[str], folder: Path) -> Tuple[str, str]:
    """Read the section of a module's document that an include names, giving the section or the problem."""
    label = f"{relative}#{heading}" if heading else relative
    if not stays_inside(relative):
        return "", f"the include {label} must stay inside its module"
    place = folder / relative
    if not place.is_file():
        return "", f"the include {label} is not a file of its module"
    try:
        section = section_text(place.read_text(encoding="utf-8"), heading)
    except (OSError, UnicodeDecodeError) as error:
        return "", f"the include {label} cannot be read: {error}"
    if section is None:
        return "", f"the include {label} has no such heading"
    if any(not is_fenced(fenced_spans(section), match.start()) for match in INCLUDE_PATTERN.finditer(section)):
        return "", f"the include {label} holds an include, which is not filled inside an included section"
    return section, ""


# CORE - FILLING ---------------------------------------------------------------- #


def fill_includes(text: str, folder: Optional[Path], facts, issues) -> str:
    """Fill each include with the section of a document of the text's own module that it names."""

    def replace(match: "re.Match[str]") -> Optional[str]:
        """Give the section one include names, or report why it cannot be filled."""
        if folder is None:
            issues.add(facts.source, f"the include {match.group(1)} cannot be filled: {issues.module_source(facts.module)} is not loaded")
            return None
        section, problem = read_section(match.group(1), match.group(2), folder)
        if problem:
            issues.add(facts.source, problem)
            return None
        return section

    return replace_unfenced(text, INCLUDE_PATTERN, replace)


def fill_envs(text: str, facts, issues) -> str:
    """Fill each env with its value from the session's envs. A secret env is never filled."""
    envs = facts.context.envs

    def replace(match: "re.Match[str]") -> Optional[str]:
        """Give one env's value, or report why it cannot be filled."""
        name = match.group(1)
        if envs.is_secret(name):
            issues.add(facts.source, f"the env {name} is a secret and is never filled in")
            return None
        if name not in envs.values:
            issues.add(facts.source, f"the env {name} is not set for this profile")
            return None
        return envs.values[name]

    return replace_unfenced(text, ENV_PATTERN, replace)


def fill_scripts(text: str, folder: Optional[Path], facts, issues) -> str:
    """Fill each script with the line that starts that script of the text's own module of the wired folder through the engine's entry script, from that module's folder."""
    if not SCRIPT_PATTERN.search(text):
        return text
    scripts, problem = module_field(folder, SCRIPTS_FIELD) if folder is not None else ({}, f"{issues.module_source(facts.module)} is not loaded")
    engine_root, wired_folder = facts.context.places.engine_root, facts.context.wired_folder

    def replace(match: "re.Match[str]") -> Optional[str]:
        """Give the line that starts one script, or report why it cannot be filled."""
        name = match.group(1)
        if name not in scripts:
            reason = problem or f"{issues.module_source(facts.module)} declares no script {name} in its {SCRIPTS_FIELD}"
            issues.add(facts.source, f"the script {name} cannot be filled: {reason}")
            return None
        return run_line(engine_root, wired_folder, str(folder), name)

    return replace_unfenced(text, SCRIPT_PATTERN, replace)


def fill_utils(text: str, folder: Optional[Path], facts, issues) -> str:
    """Fill each util with the absolute path of the file that it names in the `utils/` folder of the text's own module."""

    def replace(match: "re.Match[str]") -> Optional[str]:
        """Give the path of one util's file, or report why it cannot be filled."""
        relative = match.group(1)
        if folder is None:
            issues.add(facts.source, f"the util {relative} cannot be filled: {issues.module_source(facts.module)} is not loaded")
            return None
        if not stays_inside(relative):
            issues.add(facts.source, f"the util {relative} must stay inside the {UTILS_FOLDER_NAME} folder of its module")
            return None
        place = folder / UTILS_FOLDER_NAME / relative
        if not place.is_file():
            issues.add(facts.source, f"the util {relative} is not a file of the {UTILS_FOLDER_NAME} folder of its module")
            return None
        return str(place)

    return replace_unfenced(text, UTIL_PATTERN, replace)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def fill_placeholders(text: str, facts, issues) -> str:
    """Fill the includes first, so that an included section has its envs, scripts, and utils filled too, then the envs, then the scripts, then the utils."""
    if "{{" not in text:
        return text
    found = facts.context.places.module_folders.get(facts.module)
    folder = Path(found) if found else None
    text = fill_includes(text, folder, facts, issues)
    text = fill_envs(text, facts, issues)
    text = fill_scripts(text, folder, facts, issues)
    return fill_utils(text, folder, facts, issues)
