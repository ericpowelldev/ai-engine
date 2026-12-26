"""examples.py: list or remove the example entries in the `content/` folders of modules.

An example is a markdown document whose frontmatter has `example: true`, a JSON document whose object has it, or an object in a list directly in the object of a JSON document that has it. The modules are the folders given with `--module`, else the loaded modules that the places file of the session's wired folder names, leaving out each module inside the engine's root.

`list` prints one line per example. `remove` deletes each example document, and the whole item folder when the mark is in its `README.md`, and writes a JSON document with example entries whole again without them, keeping every other entry. With no example, both print `No examples.`

Usage: engine.py run <module path> content/skills/create-profile/scripts/examples.py list|remove [--module <folder>...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Iterator, List, Mapping, Optional, Sequence, Tuple

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.wired_folder.places import PlacesError, read_places
from lib.documents.documents import read_document
from lib.documents.item import README_FILE
from lib.files.files import read_json_object, remove_folder, render_json_object, write_whole
from lib.names.names import is_inside, path_key

# TYPES ---------------------------------------------------------------- #


class ModulesError(Exception):
    """The modules to search cannot be known, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "examples"
CONTENT_FOLDER_NAME = "content"
EXAMPLE_KEY = "example"
ENTRY_LABEL_KEYS = ("name", "term")
LIST_COMMAND = "list"
REMOVE_COMMAND = "remove"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `examples`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List or remove the example entries of modules.")
    parser.add_argument("command", choices=[LIST_COMMAND, REMOVE_COMMAND])
    parser.add_argument("--module", action="append", default=[], help="a module's folder to search, in place of the session's modules (repeatable)")
    return parser.parse_args(list(argv))


def session_modules(environ: Mapping[str, str]) -> List[Tuple[str, Path]]:
    """Give the name and folder of each loaded module that the places file of the session's wired folder names, outside the engine's root, raising ModulesError when no places file is known or readable."""
    wired = environ.get(WIRED_FOLDER_VARIABLE)
    if not wired:
        raise ModulesError(f"no modules: give --module, or run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        places = read_places(Path(wired))
    except PlacesError as error:
        raise ModulesError(str(error)) from error
    return [(name, Path(folder)) for name, folder in places.module_folders.items() if not is_inside(folder, places.engine_root)]


def chosen_modules(arguments: argparse.Namespace, environ: Mapping[str, str]) -> List[Tuple[str, Path]]:
    """Give the modules to search: the folders given, each named by its module key, else the session's."""
    if arguments.module:
        return [(path_key(folder), Path(os.path.abspath(folder))) for folder in arguments.module]
    return session_modules(environ)


def content_files(module_folder: Path, suffix: str) -> List[Path]:
    """List the files of a suffix under the module's `content/` folder, in path order."""
    return sorted((module_folder / CONTENT_FOLDER_NAME).rglob(f"*{suffix}"))


def read_json(path: Path) -> Optional[dict]:
    """Read a JSON document that holds an object, or None when it cannot be read or holds another value."""
    try:
        return read_json_object(path)
    except (OSError, ValueError):
        return None


def is_example_document(path: Path) -> bool:
    """Tell whether the frontmatter of a markdown document marks it as an example."""
    group, _body, _problem = read_document(path)
    return is_example_entry(group)


def is_example_entry(entry: Any) -> bool:
    """Tell whether a frontmatter or a JSON object marks itself as an example."""
    return isinstance(entry, dict) and entry.get(EXAMPLE_KEY) is True


def entry_lists(document: Optional[dict]) -> List[list]:
    """Give the lists of a JSON document that can hold entries: each list directly in its object."""
    return [value for value in (document or {}).values() if isinstance(value, list)]


def label_of(entry: dict, position: int) -> str:
    """Name an entry by its `name` or `term`, else by its position in its list."""
    for key in ENTRY_LABEL_KEYS:
        if isinstance(entry.get(key), str):
            return entry[key]
    return f"entry {position}"


# CORE - FINDING EXAMPLES ---------------------------------------------------------------- #


def example_documents(module: str, folder: Path) -> Iterator[Tuple[str, Path]]:
    """Yield the label and path of each markdown example of a module."""
    for path in content_files(folder, ".md"):
        if is_example_document(path):
            yield f"{module}: {path.relative_to(folder).as_posix()}", path


def example_entries(module: str, folder: Path) -> Iterator[Tuple[str, Path]]:
    """Yield the label and path of each JSON example of a module: a whole document, or an entry in one of its lists."""
    for path in content_files(folder, ".json"):
        document = read_json(path)
        if is_example_entry(document):
            yield f"{module}: {path.relative_to(folder).as_posix()}", path
            continue
        for entries in entry_lists(document):
            for position, entry in enumerate(entries):
                if is_example_entry(entry):
                    yield f"{module}: {path.relative_to(folder).as_posix()}: {label_of(entry, position)}", path


def list_examples(modules: Sequence[Tuple[str, Path]]) -> List[Tuple[str, Path]]:
    """Find every example of the modules, as a label and the file that holds it."""
    found: List[Tuple[str, Path]] = []
    for module, folder in modules:
        found.extend(example_documents(module, folder))
        found.extend(example_entries(module, folder))
    return found


# CORE - REMOVING EXAMPLES ---------------------------------------------------------------- #


def remove_entries(path: Path) -> None:
    """Write a JSON document whole again without its example entries."""
    document = read_json(path)
    if document is None:
        return
    for entries in entry_lists(document):
        entries[:] = [entry for entry in entries if not is_example_entry(entry)]
    write_whole(path, render_json_object(document))


def remove_examples(examples: Sequence[Tuple[str, Path]]) -> None:
    """Delete each example item, with its whole folder when its `README.md` is the mark, and write each JSON document again without its example entries."""
    for path in sorted({path for _label, path in examples}):
        if not path.exists():
            continue
        if path.name == README_FILE:
            remove_folder(path.parent)
        elif path.suffix == ".json" and not is_example_entry(read_json(path)):
            remove_entries(path)
        else:
            path.unlink()


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """List or remove the examples of the modules, printing one line per example, or print why the modules are unknown and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        modules = chosen_modules(arguments, environ)
    except ModulesError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    examples = list_examples(modules)
    if not examples:
        print("No examples.")
        return 0
    if arguments.command == REMOVE_COMMAND:
        remove_examples(examples)
    verb = "Removed" if arguments.command == REMOVE_COMMAND else "Example"
    for label, _path in examples:
        print(f"{verb}: {label}")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
