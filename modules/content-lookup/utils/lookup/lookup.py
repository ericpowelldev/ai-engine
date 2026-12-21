"""lookup.py: print, for a name, the definition that each loaded module brings in each content-type that holds it, in load order, each module shown by its folder with its label and the definition in effect marked.

The definitions come from the definitions file of the module in the wired folder, which is the session's. It exits 1 when nothing matches, 2 for an unknown content-type or a wired folder whose definitions file cannot be read, and changes nothing.

Usage: engine.py run <module path> lookup <name> [--content-type <name>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.issues.issues import module_text
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_module_key
from lib.files.python_file import load_python_file

definitions_file = load_python_file(Path(__file__).resolve().parent / "definitions_file.py", once=True)
definitions_path = definitions_file.definitions_path
read_definitions = definitions_file.read_definitions

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "lookup"
FIELDS_INDENT = "    "
IN_EFFECT_MARK = " (in effect)"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `lookup`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the definition that each loaded module brings of a name, and the one in effect, in each content-type that holds it.")
    parser.add_argument("name", help="the name of the entry")
    parser.add_argument("--content-type", default="", help="search this content-type only")
    return parser.parse_args(list(argv))


def matching(definitions: Sequence[dict], name: str, content_type: str) -> List[dict]:
    """Keep the definitions of a name, of one content-type when one is given."""
    return [item for item in definitions if item["name"] == name and (not content_type or item["content_type"] == content_type)]


def definition_lines(found: Sequence[Mapping]) -> List[str]:
    """Give the lines of the definitions of a name: for each content-type, a heading, then each definition in load order as its module's folder with its label, the one in effect marked, and its fields indented."""
    lines: List[str] = []
    heading = None
    for item in found:
        if (item["content_type"], item["name"]) != heading:
            heading = (item["content_type"], item["name"])
            lines.append(f"# {item['content_type']}/{item['name']}")
        mark = IN_EFFECT_MARK if item["in_effect"] else ""
        lines.append(f"- {module_text(item['module_folder'], item['module_label'])}{mark}")
        lines += [FIELDS_INDENT + line for line in json.dumps(item["fields"], indent=2, ensure_ascii=False).splitlines()]
    return lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the definitions of one name, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    wired_folder = environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        say(SCRIPT_NAME, f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
        return USAGE_EXIT_CODE
    try:
        module_key = script_module_key(environ)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    definitions = read_definitions(Path(wired_folder), module_key)
    if definitions is None:
        say(SCRIPT_NAME, f"no readable {definitions_path(module_key)} in the wired folder {wired_folder}")
        return USAGE_EXIT_CODE
    if arguments.content_type and not any(item["content_type"] == arguments.content_type for item in definitions):
        say(SCRIPT_NAME, f"{arguments.content_type!r} is not a content-type of the wired folder")
        return USAGE_EXIT_CODE
    found = matching(definitions, arguments.name, arguments.content_type)
    if not found:
        return FAILURE_EXIT_CODE
    print("\n".join(definition_lines(found)))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
