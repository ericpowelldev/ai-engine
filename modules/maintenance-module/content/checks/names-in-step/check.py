"""check.py: after a write in a module's `content/` or `procedures/`, list the places that still name a procedure or an entry that the module no longer defines.

The written file is the check's variable `ENGINE_CHECK_FILE`, and the session is read from the places file of the session's wired folder. The names that the module defines are recorded between runs in this module's data folder of the session's profile, and the first run for a module only records its names. Exit 0 when no name was removed or no place names a removed name, and 2 with one line per place otherwise.

Usage: check.py
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Set

from baseline.contributions.procedures import PROCEDURES_FOLDER_NAME
from baseline.issues.issues import module_text
from lib.files.files import write_whole
from lib.files.python_file import load_python_file

UTILS_FOLDER = Path(__file__).resolve().parents[3] / "utils"
audit_session = load_python_file(UTILS_FOLDER / "audits" / "audit_session.py", once=True)
ModuleSession = audit_session.ModuleSession
module_folder_of = audit_session.module_folder_of
module_folders = audit_session.module_folders
own_module_key = audit_session.own_module_key
read_session = audit_session.read_session
resolve_target = audit_session.resolve_target
content_links = load_python_file(UTILS_FOLDER / "links" / "content_links.py", once=True)
CONTENT_FOLDER = content_links.CONTENT_FOLDER
find_links = content_links.find_links
module_definitions = load_python_file(UTILS_FOLDER / "audits" / "module_definitions.py", once=True)
list_definitions = module_definitions.list_definitions

# CONSTANTS ---------------------------------------------------------------- #

FILE_VARIABLE = "ENGINE_CHECK_FILE"
FINDING_EXIT_CODE = 2
RECORD_FOLDER_NAME = "names-in-step"
WATCHED_FOLDERS = (CONTENT_FOLDER, PROCEDURES_FOLDER_NAME)

# HELPERS ---------------------------------------------------------------- #


def record_file(session: ModuleSession, module_key: str, module: Path) -> Path:
    """Give the file that records the names of one module between runs, in this module's data folder."""
    key = hashlib.sha256(str(module).encode("utf-8")).hexdigest()
    return Path(session.places.module_data_folder) / module_key / RECORD_FOLDER_NAME / f"{key}.json"


def read_record(path: Path) -> Optional[Set[str]]:
    """Read the names recorded by the last run, or None when there is no record."""
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return set(recorded) if isinstance(recorded, list) else None


def defined_names(session: ModuleSession, module: Path) -> Set[str]:
    """Give the names that one module defines: its procedures and the entries of its content."""
    target = resolve_target(str(module))
    return {definition.name for definition in list_definitions(session, [(target.key, target.folder)])}


def places_naming(session: ModuleSession, names: List[str]) -> List[str]:
    """List the places of the session's loaded modules that name any of the names."""
    return find_links(module_folders(session), names)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(environ: Optional[Mapping[str, str]] = None) -> int:
    """Report the places that still name a name removed since the last run, giving the finding code when there are any."""
    environ = os.environ if environ is None else environ
    written = environ.get(FILE_VARIABLE, "")
    session, _problem = read_session(environ)
    if not written or session is None:
        return 0
    module_key = own_module_key(session)
    file = Path(written).resolve()
    module = module_folder_of(file)
    if module_key is None or module is None or file.relative_to(module).parts[0] not in WATCHED_FOLDERS:
        return 0
    current = defined_names(session, module)
    record = record_file(session, module_key, module)
    before = read_record(record)
    write_whole(record, json.dumps(sorted(current)) + "\n")
    removed = sorted((before or set()) - current)
    places = places_naming(session, removed) if removed else []
    if not places:
        return 0
    print(f"These names are no longer defined by {module_text(str(module), next((loaded.label for loaded in session.resolved.modules if loaded.key == module_key), None))}, and these places still name them:", file=sys.stderr)
    print("\n".join(places), file=sys.stderr)
    return FINDING_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
