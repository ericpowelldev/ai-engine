"""load_order.py: print a profile's resolved load order: each entry in order with its folder and label, whether it loads, the file each field and each option comes from, then each skipped entry with its reason, then the warnings.

Usage: engine.py load-order --profile <folder> [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import sys
from typing import Dict, List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME
from baseline.issues.issues import Issues, module_text
from baseline.launching.machine import home_folder_of, machine_platform
from baseline.profiles.load_order import FIELD_ENABLED, FIELD_OPTIONS, FIELD_PATH, FIELD_PLACE, LoadOrderEntry
from baseline.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, SkippedEntry, resolve_profile_folder
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say
from lib.names.names import real_path
from lib.options.stack_lines import setting_lines

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "load-order"
INDENT = "   "

# HELPERS ---------------------------------------------------------------- #


def _field_line(field_name: str, value: object, sources: Dict[str, str]) -> str:
    """Give one field of an entry with its value and the file it comes from."""
    source = sources.get(field_name)
    return f"{INDENT}{field_name}: {value}" + (f"  (from {source})" if source else "")


def _not_loading_reasons(resolved: ResolvedProfile) -> Dict[str, str]:
    """Give, by the real path of its folder, why a listed entry does not load."""
    listed = {real_path(entry.path) for entry in resolved.entries}
    return {real_path(skipped.path): skipped.reason for skipped in resolved.skipped if real_path(skipped.path) in listed}


def _option_lines(module: LoadedModule) -> List[str]:
    """Give each option that a load order sets for a loaded module, with its value and the file it comes from."""
    defaults_file = os.path.join(module.folder, MODULE_FILE_NAME)
    sources = {path: source for path, source in module.setting_sources.items() if source != defaults_file}
    return [f"{INDENT}{FIELD_OPTIONS}.{line}" for line in setting_lines(module.settings, sources)]


def _entry_lines(position: int, entry: LoadOrderEntry, loaded: Dict[str, LoadedModule], reasons: Dict[str, str]) -> List[str]:
    """Give the lines of one listed entry: its folder and label with its state, each field with its file, then each option a load order sets."""
    module = loaded.get(real_path(entry.path))
    state = "loads" if module is not None else f"does not load: {reasons.get(real_path(entry.path), 'unknown')}"
    lines = [
        f"{position}. {module_text(entry.path, module.label if module is not None else None)}, {state}",
        _field_line(FIELD_PATH, entry.path, entry.sources),
        _field_line(FIELD_ENABLED, "true" if entry.enabled else "false", entry.sources),
        _field_line(FIELD_PLACE, position, entry.sources),
    ]
    return lines + (_option_lines(module) if module is not None else [])


def _skipped_line(skipped: SkippedEntry) -> str:
    """Give the line of one entry that the load order skipped."""
    return f"- {skipped.path}: {skipped.reason}  (in {skipped.file})"


# CORE - LOAD ORDER SCRIPT ---------------------------------------------------------------- #


def render_load_order(resolved: ResolvedProfile, issues: Issues) -> str:
    """Render a resolved load order as plain text for a terminal."""
    lines = [f"Load order of the profile {resolved.profile.name} ({resolved.profile.folder})"]
    if resolved.project_profile is not None:
        lines.append(f"With the project's profile {resolved.project_profile.name} ({resolved.project_profile.folder})")
    lines.append("")
    loaded = {real_path(module.folder): module for module in resolved.modules}
    reasons = _not_loading_reasons(resolved)
    for position, entry in enumerate(resolved.entries, start=1):
        lines.extend(_entry_lines(position, entry, loaded, reasons))
    if not resolved.entries:
        lines.append("(no entries)")
    listed = {real_path(entry.path) for entry in resolved.entries}
    skipped = [item for item in resolved.skipped if real_path(item.path) not in listed]
    if skipped:
        lines.extend(["", "Skipped entries:"] + [_skipped_line(item) for item in skipped])
    if len(issues):
        lines.extend(["", "Warnings:"] + [f"- {issue.source}: {issue.message}" for issue in issues])
    return "\n".join(lines) + "\n"


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the arguments: the profile's folder, and optionally a project's profile folder."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}",description="Print a profile's resolved load order.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the profile's folder")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the resolved load order and give 0, or print why the profile cannot be read and give 1."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    issues = Issues()
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        say(SCRIPT_NAME, "the home folder is not known")
        return FAILURE_EXIT_CODE
    try:
        resolved = resolve_profile_folder(os.path.abspath(arguments.profile), arguments.project_profile, engine_root or ENGINE_ROOT, home_folder, issues, environ=environ)
    except ProfileFolderError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    sys.stdout.write(render_load_order(resolved, issues))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
