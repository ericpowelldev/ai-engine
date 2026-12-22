"""The names that the content of loaded modules defines: each entry of a content-type that a module handles, each skill of an entry that has skills of its own, each skill that a module hands, and each document that a module's skills share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.gather import gather_content
from baseline.features.content.route import routed_entries
from baseline.features.issues.issues import Issues
from baseline.features.launching.machine import machine_platform
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.profiles.resolve import LoadedModule, ResolvedProfile
from baseline.features.wired_folder.places import places_of
from baseline.features.wired_folder.writer import Writer
from baseline.features.wiring.phases import PhaseRunner
from baseline.features.wiring.session_context import SessionFacts, build_session_facts
from baseline.features.wiring.wire_profile import known_brands_of
from baseline.features.wiring.wiring_load import PHASE_HAND, load_wiring, stated_amendments
from lib.documents.item import SHARED_FOLDER, SKILLS_FIELD, part_name, read_shared
from lib.forms.skill import SKILL

# CONSTANTS ---------------------------------------------------------------- #

# The folder of a module that holds the documents that its skills share.
SHARED_SKILL_DOCUMENTS = Path("content", SKILLS_FIELD, SHARED_FOLDER)

# CORE - CONTENT NAMES ---------------------------------------------------------------- #


def shared_names(module_folder: Path) -> Set[str]:
    """Give the names of the documents that a module's skills share, `~shared--<document>`, which each module has for itself."""
    return {part_name(SHARED_FOLDER, document) for document in read_shared(Path(module_folder) / SHARED_SKILL_DOCUMENTS)[0]}


def defining_modules(modules: Sequence[LoadedModule]) -> Dict[Tuple[str, str], Set[str]]:
    """Give, by content-type and name, the keys of the modules that define the name. An amendment defines none."""
    found: Dict[Tuple[str, str], Set[str]] = {}
    for content_type in gather_content(modules, known_brands_of(modules), Issues()).values():
        if content_type.name == AMENDMENTS_TYPE:
            continue
        for entry in (*content_type.entries.values(), *content_type.replaced):
            for name in (entry.name, *(part_name(entry.name, skill) for skill in entry.fields.get(SKILLS_FIELD) or ())):
                found.setdefault((content_type.name, name), set()).add(entry.module)
    return found


def with_every_feature(modules: Sequence[LoadedModule]) -> List[LoadedModule]:
    """Give the modules with each of their features on."""
    return [replace(module, settings={**module.settings, FEATURES_KEY: dict.fromkeys(module.declaration.features, True)}) for module in modules]


def hand_phase_facts(resolved: ResolvedProfile, engine_root: Path, brand: str) -> SessionFacts:
    """Run the hand phase of a wiring of a profile, which writes nothing, and give the wiring's facts with what the modules handed."""
    issues, running = Issues(), machine_platform(platform.system())
    folder = Path(resolved.profile.folder)
    places = places_of(folder, engine_root, {module.key: Path(module.folder) for module in resolved.modules})
    wirings = load_wiring(resolved.modules, brand, issues)
    content = routed_entries(gather_content(resolved.modules, known_brands_of(resolved.modules), issues), brand, running)
    facts = build_session_facts(resolved, places, str(folder), brand, running, stated_amendments(wirings), content, issues)
    PhaseRunner(wirings, resolved.modules, facts, Writer(folder, dry_run=True, brand=brand)).run(PHASE_HAND)
    return facts


def skill_names(resolved: ResolvedProfile, facts: SessionFacts) -> Set[str]:
    """Give each name that a link to a skill may name: the names that the content defines, what is off included, and those of the skills handed."""
    defined = {name for _content_type, name in defining_modules(with_every_feature(resolved.modules))}
    return defined | {value["name"] for value in facts.handoffs.get(SKILL) if isinstance(value, dict) and "name" in value}
