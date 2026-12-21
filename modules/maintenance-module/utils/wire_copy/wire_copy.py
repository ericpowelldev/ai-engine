"""wire_copy.py: wire a copy of what one module is built on, and print the wiring's issues.

The copy is a temporary profile that extends the session's profile and lists the module by its folder when the session's profile does not load it. It is wired for real, for the session's brand and without the session's project profile, in a new folder inside the system's temporary folder. That folder holds the copy's profile, its wired folder, and its data folders, and it is removed before the script ends, whatever happens. The home folder is only read. The session is read from the places file of the session's wired folder. It prints one line for each issue of the wiring, as `<source>: <message>`, and nothing when there is none. Exit 0 whatever the issues, `USAGE_EXIT_CODE` for a folder that holds no module, a session that cannot be read, or no brand, and `FAILURE_EXIT_CODE` when the copy cannot be wired.

Usage: engine.py run <module path> wire-copy <module folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import LOAD_ORDER_FILE_NAME, LOAD_ORDER_MODULES_KEY, PROFILE_FILE_NAME, stock_profile_folder_of
from baseline.launching.machine import machine_platform
from baseline.launching.variables import BRAND_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.files import render_json_object, write_whole
from lib.files.python_file import load_python_file

AUDITS_FOLDER = Path(__file__).resolve().parents[1] / "audits"
audit_session = load_python_file(AUDITS_FOLDER / "audit_session.py", once=True)
AuditTarget = audit_session.AuditTarget
ModuleSession = audit_session.ModuleSession
loaded_module_at = audit_session.loaded_module_at
read_session = audit_session.read_session
resolve_target = audit_session.resolve_target
unknown_module_problem = audit_session.unknown_module_problem

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class CopyWiring:
    """What the wiring of a copy gave: one line per issue, as `<source>: <message>`, and the count of the wiring's changes."""

    lines: List[str]
    written: int


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "wire-copy"
COPY_PROFILE_NAME = "wire-copy"
COPY_FOLDER_PREFIX = "wire-copy-"
NO_BRAND_PROBLEM = f"no brand is known: run the script in a session, where {BRAND_VARIABLE} is set"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `wire-copy`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Wire a copy of what one module is built on, and print the wiring's issues.")
    parser.add_argument("module", help="the folder of the module to audit")
    return parser.parse_args(list(argv))


def write_copy_profile(folder: Path, session: ModuleSession, target: AuditTarget, brands: List[str], name: str) -> None:
    """Write a profile with the name given in the folder: it extends the session's profile, names the brands, and lists the module by its folder when the session's profile does not load it."""
    write_whole(folder / PROFILE_FILE_NAME, render_json_object({"name": name, "extends": session.places.profile_folder, "brands": brands}))
    if loaded_module_at(session, target.folder) is None:
        write_whole(folder / LOAD_ORDER_FILE_NAME, render_json_object({LOAD_ORDER_MODULES_KEY: [{"path": str(target.folder)}]}))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def wire_copy(session: ModuleSession, target: AuditTarget, brand: str, temporary_parent: Optional[Path] = None) -> CopyWiring:
    """Wire a copy of what the module is built on for the brand, in a new folder inside the temporary parent (the system's temporary folder when None), remove the folder, and give the issues and the count of changes. Raises ValueError or OSError when the copy cannot be wired."""
    engine_root = str(session.places.engine_root)
    with tempfile.TemporaryDirectory(prefix=COPY_FOLDER_PREFIX, dir=None if temporary_parent is None else str(temporary_parent)) as temporary:
        folder = Path(os.path.realpath(temporary)) / COPY_PROFILE_NAME
        write_copy_profile(folder, session, target, [brand], COPY_PROFILE_NAME)
        result = wire_profile(
            str(folder),
            brand,
            engine_root=engine_root,
            stock_profile_folder=stock_profile_folder_of(engine_root),
            home_folder=session.home_folder,
            platform=machine_platform(platform.system()),
            environ=os.environ,
        )
        return CopyWiring([f"{issue.source}: {issue.message}" for issue in result.issues], len(result.changes))


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, temporary_parent: Optional[Path] = None) -> int:
    """Wire a copy of what the module is built on and print the wiring's issues."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    session, problem = read_session(environ)
    target = resolve_target(arguments.module)
    if target is None:
        say(SCRIPT_NAME, unknown_module_problem(arguments.module, problem))
        return USAGE_EXIT_CODE
    if session is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    if not session.brand:
        say(SCRIPT_NAME, NO_BRAND_PROBLEM)
        return USAGE_EXIT_CODE
    try:
        copy = wire_copy(session, target, session.brand, temporary_parent)
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, f"the copy cannot be wired for {session.brand}: {error}")
        return FAILURE_EXIT_CODE
    if copy.lines:
        print("\n".join(copy.lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
