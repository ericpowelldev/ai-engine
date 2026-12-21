"""entry_context.py: print what an entry of one content-type needs to know: where it may go, its limits, and what already covers it. It writes nothing.

The session is read from the places file of the wired folder given with `--wired`, else of the session's wired folder. It prints the module that handles the content-type and the content-type's place in a module, the places an entry may go (that place in each loaded module outside the engine's root), the limits in effect, the entries whose name or text holds every word of the keyword with whether each is in effect, and each name that two modules define. A missing or unknown content-type lists the content-types and exits 2.

Usage: run.sh run <entry name> context <content-type> [<keyword>...] [--wired <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Set

from baseline.content.gather import ContentType, handled_content_types, handler_limits
from baseline.content.validator import load_validator, run_validator
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, session_places
from baseline.wired_folder.places import Places

# TYPES ---------------------------------------------------------------- #


class ContextError(Exception):
    """The session of the entry cannot be read, with the reason as its message."""


@dataclass(frozen=True)
class ListedEntry:
    """One entry of the content-type as one module defines it: its name, the module's entry name, and its fields."""

    name: str
    module: str
    fields: dict


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "context"
NOTHING = "(none)"
WORD_PATTERN = re.compile(r"\w+")

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `context`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the context of an entry of one content-type, writing nothing.")
    parser.add_argument("content_type", nargs="?", default="", help="the content-type of the entry")
    parser.add_argument("keyword", nargs="*", help="the words that name or describe the entry")
    parser.add_argument("--wired", help="the wired folder whose places file names the session, in place of the session's")
    return parser.parse_args(list(argv))


def read_session_places(given_wired: Optional[str], environ: Mapping[str, str]) -> Places:
    """Read the places file of the wired folder given, else of the session's, raising ContextError when none is known or it is unusable."""
    if not (given_wired or environ.get(WIRED_FOLDER_VARIABLE)):
        raise ContextError(f"no wired folder: give --wired, or run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        return session_places(environ, given_wired)
    except ScriptSessionError as error:
        raise ContextError(str(error)) from error


def resolve_session_profile(places: Places, environ: Mapping[str, str]) -> ResolvedProfile:
    """Resolve the profile that the places name, with the project's profile laid over it, raising ContextError when it cannot be resolved."""
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise ContextError("the home folder is not known")
    try:
        return resolve_profile_folder(places.profile_folder, places.project_profile_folder, places.engine_root, home_folder, Issues())
    except ProfileFolderError as error:
        raise ContextError(str(error)) from error


def words_of(text: str) -> Set[str]:
    """Split a text into its lower case words."""
    return set(WORD_PATTERN.findall(text.lower()))


def texts_of(value: Any) -> Iterator[str]:
    """Yield every text inside a value of an entry's fields."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from texts_of(item)
    elif isinstance(value, list):
        for item in value:
            yield from texts_of(item)


def holds_keyword(entry: ListedEntry, keyword: str) -> bool:
    """Tell whether each word of the keyword is a whole word of the entry's name or text, ignoring case."""
    wanted = words_of(keyword)
    return bool(wanted) and wanted <= words_of(" ".join([entry.name, *texts_of(entry.fields)]))


def is_inside(folder: str, root: str) -> bool:
    """Tell whether a folder is the root or lies below it, with links followed."""
    folder_path, root_path = Path(folder).resolve(), Path(root).resolve()
    return folder_path == root_path or root_path in folder_path.parents


def content_items(module: LoadedModule, content_type: ContentType) -> List[Path]:
    """List the items of the content-type in one module, in name order: a path that names a file is its one item."""
    place = Path(module.folder) / content_type.path
    if place.is_file():
        return [place]
    if not place.is_dir():
        return []
    return sorted((item for item in place.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def unknown_content_type(content_types: Mapping[str, ContentType], given: str) -> int:
    """List the content-types on standard error and give the exit code of a usage error."""
    shown = f"{given!r} is not a content-type" if given else "a content-type is required"
    say(SCRIPT_NAME, f"{shown}. The content-types are:")
    for name in content_types:
        print(f"- {name}", file=sys.stderr)
    return USAGE_EXIT_CODE


# CORE - ENTRIES ---------------------------------------------------------------- #


def listed_entries(content_type: ContentType, modules: Sequence[LoadedModule], limits: dict) -> List[ListedEntry]:
    """Run the content-type's validator on the items of every loaded module in load order, keeping each module's entries apart."""
    function, _problem = load_validator(content_type.handler_folder / content_type.validator)
    if function is None:
        return []
    listed: List[ListedEntry] = []
    for module in modules:
        for item in content_items(module, content_type):
            entries, _problems = run_validator(function, item, dict(limits))
            listed.extend(ListedEntry(entry["name"], module.name, entry["fields"]) for entry in entries)
    return listed


def module_in_effect(listed: Sequence[ListedEntry]) -> Dict[str, str]:
    """Map each entry's name to the module whose entry is in effect: the last one in load order that defines it."""
    return {entry.name: entry.module for entry in listed}


# CORE - LINES ---------------------------------------------------------------- #


def content_type_lines(content_type: ContentType) -> List[str]:
    """Give the lines of the content-type: the module that handles it and its place in a module."""
    return ["# Content-type", f"{content_type.name}: handled by {content_type.handler}, its place in a module: {content_type.path}"]


def place_lines(content_type: ContentType, modules: Sequence[LoadedModule], engine_root: str) -> List[str]:
    """Give the lines of the content-type's place in each loaded module outside the engine's root, each marked as existing or absent."""
    lines = ["", "# Places an entry may go"]
    for module in modules:
        if is_inside(module.folder, engine_root):
            continue
        place = Path(module.folder) / content_type.path
        lines.append(f"- {module.name}: {place} ({'exists' if place.exists() else 'absent'})")
    return lines if len(lines) > 2 else lines + [NOTHING]


def limit_lines(limits: dict) -> List[str]:
    """Give the lines of the limits in effect for the content-type."""
    lines = ["", "# Limits in effect"]
    lines.extend(f"- {name}: {value}" for name, value in limits.items())
    return lines if limits else lines + [NOTHING]


def match_lines(listed: Sequence[ListedEntry], in_effect: Mapping[str, str], keyword: str) -> List[str]:
    """Give the lines of each entry that holds the keyword, with its module and whether it is in effect."""
    lines = ["", f"# Entries that hold the keyword: {keyword or NOTHING}"]
    for entry in listed:
        if holds_keyword(entry, keyword):
            state = "in effect" if in_effect.get(entry.name) == entry.module else "not in effect"
            lines.append(f"- {entry.name}: module {entry.module}, {state}")
    return lines if len(lines) > 2 else lines + [NOTHING]


def clash_lines(listed: Sequence[ListedEntry], in_effect: Mapping[str, str]) -> List[str]:
    """Give the lines of each name that more than one module defines, with the module in effect."""
    modules_of: Dict[str, List[str]] = {}
    for entry in listed:
        modules_of.setdefault(entry.name, []).append(entry.module)
    lines = ["", "# Names that two modules define"]
    for name, modules in modules_of.items():
        if len(modules) > 1:
            lines.append(f"- {name}: modules {', '.join(modules)}; in effect: {in_effect[name]}")
    return lines if len(lines) > 2 else lines + [NOTHING]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the context of an entry for the session that the places file names, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        places = read_session_places(arguments.wired, environ)
        resolved = resolve_session_profile(places, environ)
    except ContextError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    content_types = handled_content_types(resolved.modules)
    content_type = content_types.get(arguments.content_type)
    if content_type is None:
        return unknown_content_type(content_types, arguments.content_type)
    limits = handler_limits(resolved.modules)(content_type.name)
    listed = listed_entries(content_type, resolved.modules, limits)
    in_effect = module_in_effect(listed)
    keyword = " ".join(arguments.keyword)
    lines = [
        *content_type_lines(content_type),
        *place_lines(content_type, resolved.modules, places.engine_root),
        *limit_lines(limits),
        *match_lines(listed, in_effect, keyword),
        *clash_lines(listed, in_effect),
    ]
    print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
