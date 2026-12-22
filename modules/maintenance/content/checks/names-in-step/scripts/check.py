"""check.py: after a write in a module's `content/`, list the places that still name a skill or an entry that the module no longer defines.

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
from typing import Mapping, Optional, Set

from baseline.features.issues.issues import module_text
from baseline.features.modules.module_code import import_module_file
from lib.files.files import write_whole
from lib.names.names import path_key
from lib.runs.bash_check import FILE_VARIABLE, FINDING_CODE

# A check's script starts outside its module's package, so it imports the module's code by path.
FEATURE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits"
content_links = import_module_file(FEATURE_FOLDER / "content_links.py")
content_names = import_module_file(FEATURE_FOLDER / "content_names.py")
wired_copy = import_module_file(FEATURE_FOLDER / "wired_copy.py")
session_reading = import_module_file(FEATURE_FOLDER / "session.py")
target = import_module_file(FEATURE_FOLDER / "target.py")

# CONSTANTS ---------------------------------------------------------------- #

RECORD_FOLDER_NAME = "names-in-step"

# HELPERS ---------------------------------------------------------------- #


def record_file(module_data_folder: str, module: Path) -> Path:
    """Give the file that records the names of one module between runs, in this module's data folder."""
    key = hashlib.sha256(str(module).encode("utf-8")).hexdigest()
    return Path(module_data_folder) / path_key(session_reading.OWN_MODULE_FOLDER) / RECORD_FOLDER_NAME / f"{key}.json"


def read_record(path: Path) -> Optional[Set[str]]:
    """Read the names recorded by the last run, or None when there is no record."""
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return set(recorded) if isinstance(recorded, list) else None


def modules_with(session, audited) -> list:
    """Give the modules of the session's profile with the written one among them, whether the profile loads it or not."""
    with wired_copy.copy_profile(session, wired_copy.every_feature_entry(audited)) as folder:
        return wired_copy.resolve_copy(folder, session, session.places.engine_root, session.places.project_profile_folder).modules


def defined_names(modules: list, module_key: str) -> Set[str]:
    """Give the names that one module defines, what is off included: the entries of its content and the documents that its skills share."""
    every = content_names.with_every_feature(modules)
    entries = {name for (_content_type, name), keys in content_names.defining_modules(every).items() if module_key in keys}
    return entries.union(*(content_names.shared_names(module.folder) for module in every if module.key == module_key))


def places_naming(module_folders: list, removed: list) -> list:
    """Give the places that name a removed name, leaving out, for a shared document, each module that has its own of that name."""
    places = []
    for name in removed:
        naming = [(key, folder) for key, folder in module_folders if name not in content_names.shared_names(folder)]
        places.extend(content_links.find_links(naming, [name]))
    return places


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(environ: Optional[Mapping[str, str]] = None) -> int:
    """Report the places that still name a name removed since the last run, giving the finding code when there are any."""
    environ = os.environ if environ is None else environ
    written = environ.get(FILE_VARIABLE, "")
    session, _problem = session_reading.read_session(environ)
    if not written or session is None:
        return 0
    file = Path(written).resolve()
    module = target.module_folder_of(file)
    if module is None or file.relative_to(module).parts[0] != content_links.CONTENT_FOLDER:
        return 0
    audited, _problem = target.resolve_target(str(module))
    if audited is None:
        return 0
    modules = modules_with(session, audited)
    written_module = next((loaded for loaded in modules if loaded.key == audited.key), None)
    if written_module is None:
        return 0
    current = defined_names(modules, audited.key)
    record = record_file(session.places.module_data_folder, module)
    before = read_record(record)
    write_whole(record, json.dumps(sorted(current)) + "\n")
    removed = sorted((before or set()) - current)
    places = places_naming(session.module_folders, removed)
    if not places:
        return 0
    print(f"These names are no longer defined by {module_text(str(module), written_module.label)}, and these places still name them:", file=sys.stderr)
    print("\n".join(places), file=sys.stderr)
    return FINDING_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
