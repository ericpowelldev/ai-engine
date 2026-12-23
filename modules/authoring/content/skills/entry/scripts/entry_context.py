"""entry_context.py: print what an entry of one content-type needs to know: where it may go, its limits, and what already covers it. It writes nothing.

The session is read from the places file of the session's wired folder. It prints the module that handles the content-type and the content-type's place in a module, the places an entry may go (that place in each loaded module outside the engine's root), the limits in effect (those of the content-type and the general ones that apply to a piece of it), the entries whose name or text holds every word of the keyword with whether each is in effect, a shared document being an entry of its own under `~shared--<document>`, and each name that two modules define. A missing or unknown content-type lists the content-types and exits 2.

Usage: engine.py run <module path> content/skills/entry/scripts/entry_context.py <content-type> [<keyword>...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.content.gather import ContentType, content_items, handled_content_types, type_limits
from baseline.features.content.validator import load_validator, run_validator
from baseline.features.issues.issues import Issues, module_text, module_texts
from baseline.features.profiles.limits import BODY_AMENDED_LIMIT
from baseline.features.profiles.resolve import LoadedModule
from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, session_places
from baseline.features.wired_folder.places import Places
from baseline.features.wired_folder.writer import PART_BODY, PART_DESCRIPTION
from lib.documents.item import SHARED_FIELD, SHARED_FOLDER, part_name
from lib.names.names import is_inside
from lib.options.caps import CUT_PERCENT_KEY
from lib.options.limits import ALWAYS_ON_TOTAL_LIMIT, GENERAL_LIMITS, HARD_CAP_LIMIT
from lib.options.options_table import option_rows

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ListedEntry:
    """One entry of the content-type as one module defines it: its name, the module as messages show it, its fields, and for a shared document the names of the entries that share it."""

    name: str
    module: str
    fields: dict
    shared_by: Tuple[str, ...] = ()


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "entry_context"
NOTHING = "(none)"
NO_LIMIT = "none"
# The general limits that a content-type's own group replaces, each with the limits of that group that do so.
replacing_limits = {PART_BODY: (PART_BODY,), BODY_AMENDED_LIMIT: (PART_BODY, BODY_AMENDED_LIMIT), PART_DESCRIPTION: (PART_DESCRIPTION,)}
# What each general limit that applies to a piece limits, in the order shown.
GENERAL_HOLDS = {
    PART_BODY: "one body",
    BODY_AMENDED_LIMIT: "one body with what amendments added",
    PART_DESCRIPTION: "one description",
    ALWAYS_ON_TOTAL_LIMIT: "a file's whole always-on text",
    HARD_CAP_LIMIT: "the most of one body and of a file's whole always-on text",
    CUT_PERCENT_KEY: "the percentage below a cap that a cut goes",
}
WORD_PATTERN = re.compile(r"\w+")

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `context`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the context of an entry of one content-type, writing nothing.")
    parser.add_argument("content_type", nargs="?", default="", help="the content-type of the entry")
    parser.add_argument("keyword", nargs="*", help="the words that name or describe the entry")
    return parser.parse_args(list(argv))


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
    """Tell whether each word of the keyword is a whole word of the entry's name or own text, ignoring case."""
    wanted = words_of(keyword)
    own = {key: value for key, value in entry.fields.items() if key != SHARED_FIELD}
    return bool(wanted) and wanted <= words_of(" ".join([entry.name, *texts_of(own)]))


def unknown_content_type(content_types: Mapping[str, ContentType], given: str) -> int:
    """List the content-types on standard error and give the exit code of a usage error."""
    shown = f"{given!r} is not a content-type" if given else "a content-type is required"
    say(SCRIPT_NAME, f"{shown}. The content-types are:")
    for name in content_types:
        print(f"- {name}", file=sys.stderr)
    return USAGE_EXIT_CODE


# CORE - ENTRIES ---------------------------------------------------------------- #


def shared_entries(entries: Sequence[ListedEntry]) -> List[ListedEntry]:
    """Give each document that one module's entries share, once, as an entry of its own."""
    texts: Dict[str, str] = {}
    sharers: Dict[str, List[str]] = {}
    for entry in entries:
        for document, text in entry.fields.get(SHARED_FIELD, {}).items():
            texts[document] = text
            sharers.setdefault(document, []).append(entry.name)
    return [ListedEntry(part_name(SHARED_FOLDER, document), entries[0].module, {"body": text}, tuple(sharers[document])) for document, text in texts.items()]


def is_in_effect(entry: ListedEntry, in_effect: Mapping[str, str]) -> bool:
    """Tell whether an entry is in effect: a shared document is while one of the entries that share it is."""
    return any(in_effect.get(name) == entry.module for name in entry.shared_by or (entry.name,))


def listed_entries(content_type: ContentType, modules: Sequence[LoadedModule], limits: dict) -> Tuple[List[ListedEntry], Optional[str]]:
    """Run the content-type's validator on the items of every loaded module in load order, keeping each module's entries apart, and give the problem that kept the validator from loading, if any."""
    function, problem = load_validator(content_type.handler_folder / content_type.validator)
    if function is None:
        return [], problem
    listed: List[ListedEntry] = []
    for module in modules:
        own: List[ListedEntry] = []
        for item in content_items(module, content_type):
            entries, _problems = run_validator(function, item, dict(limits))
            own.extend(ListedEntry(entry["name"], module_text(module.folder, module.label), entry["fields"]) for entry in entries)
        listed.extend([*own, *shared_entries(own)])
    return listed, None


def module_in_effect(listed: Sequence[ListedEntry]) -> Dict[str, str]:
    """Map each entry's name to the module whose entry is in effect: the last one in load order that defines it. A shared document is left out, each module having its own."""
    return {entry.name: entry.module for entry in listed if not entry.shared_by}


# CORE - LINES ---------------------------------------------------------------- #


def content_type_lines(content_type: ContentType, modules: Sequence[LoadedModule]) -> List[str]:
    """Give the lines of the content-type: the module that handles it and its place in a module."""
    return ["# Content-type", f"{content_type.name}: handled by {module_texts(modules)[content_type.handler]}, its place in a module: {content_type.path}"]


def place_lines(content_type: ContentType, modules: Sequence[LoadedModule], engine_root: str) -> List[str]:
    """Give the lines of the content-type's place in each loaded module outside the engine's root, each marked as existing or absent."""
    lines = ["", "# Places an entry may go"]
    for module in modules:
        if is_inside(module.folder, engine_root):
            continue
        place = Path(module.folder) / content_type.path
        lines.append(f"- {module_text(module.folder, module.label)}: {place} ({'exists' if place.exists() else 'absent'})")
    return lines if len(lines) > 2 else lines + [NOTHING]


def limit_rows(limits: Mapping[str, Any], content_type: str) -> List[Tuple[str, Any, str]]:
    """List each limit in effect on a piece of the content-type by its dotted name: those of its own group, then each general one that applies, with what it limits."""
    own = limits.get(content_type, {})
    general = limits.get(GENERAL_LIMITS, {})
    replaced = [name for name, replacing in replacing_limits.items() if any(limit in own for limit in replacing)]
    return [
        *((name, value, "") for name, value in option_rows(own, f"{content_type}.")),
        *((f"{GENERAL_LIMITS}.{name}", general[name], holds) for name, holds in GENERAL_HOLDS.items() if name in general and name not in replaced),
    ]


def limit_lines(rows: Sequence[Tuple[str, Any, str]]) -> List[str]:
    """Give the lines of the limits in effect, a limit of 0 shown as no limit."""
    lines = ["", "# Limits in effect"]
    lines.extend(f"- {name}: {NO_LIMIT if value == 0 else value}{f' ({holds})' if holds else ''}" for name, value, holds in rows)
    return lines if rows else lines + [NOTHING]


def match_lines(listed: Sequence[ListedEntry], in_effect: Mapping[str, str], keyword: str, validator_problem: Optional[str] = None) -> List[str]:
    """Give the lines of each entry that holds the keyword, with its module and whether it is in effect. With no entry to show, give the problem that kept the validator from loading, when there is one."""
    lines = ["", f"# Entries that hold the keyword: {keyword or NOTHING}"]
    for entry in listed:
        if holds_keyword(entry, keyword):
            state = "in effect" if is_in_effect(entry, in_effect) else "not in effect"
            lines.append(f"- {entry.name}: module {entry.module}, {state}")
    return lines if len(lines) > 2 else lines + [validator_problem or NOTHING]


def clash_lines(listed: Sequence[ListedEntry], in_effect: Mapping[str, str]) -> List[str]:
    """Give the lines of each name that more than one module defines, with the module in effect."""
    modules_of: Dict[str, List[str]] = {}
    for entry in listed:
        if not entry.shared_by:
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
        places = session_places(environ)
        resolved = resolve_script_profile(environ, places.engine_root, Issues(), places.profile_folder, places.project_profile_folder)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    content_types = handled_content_types(resolved.modules)
    content_type = content_types.get(arguments.content_type)
    if content_type is None:
        return unknown_content_type(content_types, arguments.content_type)
    limits = type_limits(content_type.name, resolved.limits)
    listed, validator_problem = listed_entries(content_type, resolved.modules, limits)
    in_effect = module_in_effect(listed)
    keyword = " ".join(arguments.keyword)
    lines = [
        *content_type_lines(content_type, resolved.modules),
        *place_lines(content_type, resolved.modules, places.engine_root),
        *limit_lines(limit_rows(resolved.limits, content_type.name)),
        *match_lines(listed, in_effect, keyword, validator_problem),
        *clash_lines(listed, in_effect),
    ]
    print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
