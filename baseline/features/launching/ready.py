"""Make a profile ready to launch: add it to the known profiles, wire it for the brand of each agent module it loads, and write its launchers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

from baseline.features.wiring.wire_profile import wire_profile
from baseline.file_names import LAUNCH_FACTS_PATH, WIRING_LOG_PATH, stock_profile_folder_of
from baseline.features.issues.issues import Issues
from baseline.features.launching.launch_facts import LaunchFacts, read_launch_facts
from baseline.features.launching.launcher_texts import CMD_SUFFIX
from baseline.features.launching.launchers import BRAND_KEY, LAUNCHERS_KEY, PROFILE_KEY, load_record, write_profile_launchers
from baseline.features.launching.machine import Machine
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.known import add_known_profile
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.wired_folder.location import wired_folder_of
from lib.files.files import read_json_object
from lib.names.system_paths import same_path

# TYPES ---------------------------------------------------------------- #


@dataclass
class ReadyProfile:
    """What making a profile ready did: its name and folder, the brands wired, its launchers by brand, and the lines to show. A profile that cannot be read has a problem and nothing else."""

    folder: str
    name: str = ""
    problem: Optional[str] = None
    wired_brands: List[str] = field(default_factory=list)
    launchers: Dict[str, str] = field(default_factory=dict)
    lines: List[str] = field(default_factory=list)


# HELPERS ---------------------------------------------------------------- #


def _launchers_of(engine_root: Path, folder: str) -> Dict[str, str]:
    """Map each brand to the name of the recorded launcher of a profile folder."""
    record, _lines = load_record(engine_root)
    entries = (record or {}).get(LAUNCHERS_KEY)
    if not isinstance(entries, dict):
        return {}
    found: Dict[str, str] = {}
    for name, entry in sorted(entries.items()):
        if isinstance(entry, dict) and same_path(str(entry.get(PROFILE_KEY, "")), folder) and not name.endswith(CMD_SUFFIX):
            found[str(entry.get(BRAND_KEY, ""))] = name
    return found


# CORE - READY PROFILE ---------------------------------------------------------------- #


def wire_brand(ready: ReadyProfile, brand: str, engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> Optional[LaunchFacts]:
    """Wire the profile for one brand, adding a line for a failure or for the wiring's issues, and give the launch facts that the wiring handed."""
    try:
        result = wire_profile(
            ready.folder,
            brand,
            engine_root=str(engine_root),
            stock_profile_folder=stock_profile_folder_of(str(engine_root)),
            home_folder=str(machine.home),
            platform=machine.platform,
            environ=environ,
        )
    except (OSError, ValueError) as error:
        ready.lines.append(f"the profile {ready.name!r} is not wired for the brand {brand!r}: {error}")
        return None
    ready.wired_brands.append(brand)
    if len(result.issues):
        ready.lines.append(f"the wiring of the profile {ready.name!r} for the brand {brand!r} has {len(result.issues)} issues, in {result.wired_folder / WIRING_LOG_PATH}")
    return result.launch_facts


def stored_launch_facts(profile_folder: str, brand: str) -> Optional[LaunchFacts]:
    """Read the launch facts that the last wiring of a profile's own wired folder for a brand left, or give None when there are none to use."""
    file = wired_folder_of(Path(profile_folder), brand) / LAUNCH_FACTS_PATH
    try:
        facts, _problem = read_launch_facts(read_json_object(file))
    except (OSError, ValueError):
        return None
    return facts


def write_ready_launchers(ready: ReadyProfile, engine_root: Path, brands: Sequence[str], facts: Mapping[str, LaunchFacts], machine: Machine, environ: Optional[Mapping[str, str]] = None) -> None:
    """Write the launchers of a ready profile for its brands from the launch facts by brand, removing those of a brand it no longer has, and note its launchers and the lines. A profile with no brand and no launcher leaves the record as it is."""
    if not brands and not _launchers_of(engine_root, ready.folder):
        return
    ready.lines += write_profile_launchers(engine_root, Path(ready.folder), ready.name, brands, facts, machine, environ)
    ready.launchers = _launchers_of(engine_root, ready.folder)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def ready_profile(profile_folder: str, *, engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> ReadyProfile:
    """Add a profile to the known profiles, wire it for the brand of each agent module it loads, and write its launchers. A brand with no launch facts gets a line and no launcher, and the rest still happens."""
    issues = Issues()
    folder = os.path.abspath(profile_folder)
    profile = read_named_profile(folder, issues, engine_root=str(engine_root), home_folder=str(machine.home), environ=environ)
    if profile is None:
        return ReadyProfile(folder, problem="; ".join(issue.message for issue in issues))
    ready = ReadyProfile(folder, profile.name, lines=[f"{issue.source}: {issue.message}" for issue in issues])
    ready.lines += add_known_profile(engine_root, Path(folder))
    brands = brands_of_profile(folder, str(machine.home), str(engine_root), environ)
    facts: Dict[str, LaunchFacts] = {}
    for brand in brands:
        handed = wire_brand(ready, brand, engine_root, machine, environ)
        if handed is not None:
            facts[brand] = handed
    write_ready_launchers(ready, engine_root, brands, facts, machine, environ)
    return ready
