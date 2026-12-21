"""lookup.py: print the definition in effect of a name in each content-type that holds it, with the module that brings it and that module's folder.

The definitions come from the definitions file of the entry the script was started under in the session's wired folder, and each module's folder from that wired folder's places file. The wired folder is the one given with `--wired`, else the session's. It exits 1 when nothing matches, 2 for an unknown content-type or a wired folder whose files cannot be read, and changes nothing.

Usage: run.sh run <entry name> lookup <name> [--content-type <name>] [--wired <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_entry_name
from baseline.wired_folder.places import PlacesError, read_places
from lib.files.python_file import load_python_file

definitions_file = load_python_file(Path(__file__).resolve().parent / "definitions_file.py", once=True)
definitions_path = definitions_file.definitions_path
read_definitions = definitions_file.read_definitions

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "lookup"
FIELDS_INDENT = "    "

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `lookup`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the definition in effect of a name, in each content-type that holds it.")
    parser.add_argument("name", help="the name of the entry")
    parser.add_argument("--content-type", default="", help="search this content-type only")
    parser.add_argument("--wired", help="the wired folder, in place of the session's")
    return parser.parse_args(list(argv))


def matching(definitions: Sequence[dict], name: str, content_type: str) -> List[dict]:
    """Keep the definitions of a name, of one content-type when one is given."""
    return [item for item in definitions if item["name"] == name and (not content_type or item["content_type"] == content_type)]


def definition_lines(item: Mapping, module_folders: Mapping[str, str]) -> List[str]:
    """Give the lines of one definition: its content-type and name, its module with the module's folder, and its fields indented."""
    folder = module_folders.get(item["module"], "folder unknown")
    lines = [f"# {item['content_type']}/{item['name']}", f"- module {item['module']} ({folder})"]
    lines += [FIELDS_INDENT + line for line in json.dumps(item["fields"], indent=2, ensure_ascii=False).splitlines()]
    return lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the definitions in effect of one name, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    wired_folder = arguments.wired or environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        say(SCRIPT_NAME, f"no wired folder: give --wired, or run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
        return USAGE_EXIT_CODE
    try:
        module_folders: Dict[str, str] = read_places(Path(wired_folder)).module_folders
    except PlacesError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    try:
        entry_name = script_entry_name(environ)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    definitions = read_definitions(Path(wired_folder), entry_name)
    if definitions is None:
        say(SCRIPT_NAME, f"no readable {definitions_path(entry_name)} in the wired folder {wired_folder}")
        return USAGE_EXIT_CODE
    if arguments.content_type and not any(item["content_type"] == arguments.content_type for item in definitions):
        say(SCRIPT_NAME, f"{arguments.content_type!r} is not a content-type of the wired folder")
        return USAGE_EXIT_CODE
    found = matching(definitions, arguments.name, arguments.content_type)
    if not found:
        return FAILURE_EXIT_CODE
    for item in found:
        print("\n".join(definition_lines(item, module_folders)))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
