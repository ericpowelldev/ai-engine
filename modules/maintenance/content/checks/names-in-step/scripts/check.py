"""check.py: after a write in a module's `content/`, list the places that still name a skill or a shared document that the module no longer defines.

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
from typing import Mapping, Optional, Set, Tuple

from baseline.features.entry.script_session import ScriptSessionError
from baseline.features.issues.issues import module_text
from baseline.features.modules.module_code import import_module_file
from lib.files.files import write_whole
from lib.runs.bash_check import FILE_VARIABLE, FINDING_CODE

# A check's script starts outside its module's package, so it imports the module's code by path.
FEATURE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits"
content_links = import_module_file(FEATURE_FOLDER / "content_links.py")
content_names = import_module_file(FEATURE_FOLDER / "content_names.py")
files = import_module_file(FEATURE_FOLDER / "rules" / "files.py")
session_reading = import_module_file(FEATURE_FOLDER / "session.py")
target = import_module_file(FEATURE_FOLDER / "target.py")
wired_copy = import_module_file(FEATURE_FOLDER / "wired_copy.py")

# CONSTANTS ---------------------------------------------------------------- #

RECORD_FOLDER_NAME = "names-in-step"

# HELPERS ---------------------------------------------------------------- #


def record_file(data_folder: Path, module: Path) -> Path:
    """Give the file that records the names of one module between runs, in this module's data folder."""
    key = hashlib.sha256(str(module).encode("utf-8")).hexdigest()
    return Path(data_folder) / RECORD_FOLDER_NAME / f"{key}.json"


def read_record(path: Path) -> Optional[Set[str]]:
    """Read the names recorded by the last run, or None when there is no record."""
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return set(recorded) if isinstance(recorded, list) else None


def defined_names(session, audited) -> Tuple[Optional[str], Set[str], Set[str]]:
    """Give the written module's label, the names that it defines, what is off included (its skills and the documents that its skills share), and each skill name that any module brings. The module is read in the session's profile, whether the profile loads it or not, and all three are empty when it cannot be loaded."""
    with wired_copy.copy_profile(session, Path(session.places.engine_root), audited.folder, wired_copy.every_feature_configuration(audited)) as folder:
        resolved = wired_copy.resolve_copy(folder, session, session.places.engine_root, session.places.project_profile_folder)
        written = next((loaded for loaded in resolved.modules if loaded.key == audited.key), None)
        if written is None:
            return None, set(), set()
        _facts, links = content_names.skill_links(resolved, session.places.engine_root, wired_copy.session_brands(session))
    skills = {name for name, keys in links.items() if audited.key in keys}
    return module_text(str(written.folder), written.label), skills | content_names.shared_names(written.folder), set(links)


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
    module = files.module_of(file)
    if module is None or file.relative_to(module).parts[0] != content_links.CONTENT_FOLDER:
        return 0
    audited, _problem = target.resolve_target(str(module))
    if audited is None:
        return 0
    shown, current, linked = defined_names(session, audited)
    if shown is None:
        return 0
    try:
        data_folder = session_reading.own_data_folder(session.places)
    except ScriptSessionError:
        return 0
    record = record_file(data_folder, module)
    before = read_record(record)
    write_whole(record, json.dumps(sorted(current)) + "\n")
    removed = sorted((before or set()) - current - linked)
    places = places_naming(session.module_folders, removed)
    if not places:
        return 0
    print(f"These names are no longer defined by {shown}, and these places still name them. Correct each place now:", file=sys.stderr)
    print("\n".join(places), file=sys.stderr)
    return FINDING_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
