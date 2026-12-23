"""The names that the content of loaded modules defines: the text names of each entry of a content-type that a module handles and of each skill of an entry that has skills of its own, the names of the skills that a link may name, and each document that a module's skills share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.collect import read_skills
from baseline.features.content.gather import gather_content
from baseline.features.content.route import PLATFORMS, routed_entries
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
from lib.forms.skill import DEFAULT_CONTENT_TYPE, SKILL

from .declared import CONTENT_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

# The folder of a module that holds the documents that its skills share.
SHARED_SKILL_DOCUMENTS = Path(CONTENT_FOLDER, SKILLS_FIELD, SHARED_FOLDER)

# CORE - CONTENT NAMES ---------------------------------------------------------------- #


def shared_names(module_folder: Path) -> Set[str]:
    """Give the names of the documents that a module's skills share, `~shared--<document>`, which each module has for itself."""
    return {part_name(SHARED_FOLDER, document) for document in read_shared(Path(module_folder) / SHARED_SKILL_DOCUMENTS)[0]}


def defining_modules(resolved: ResolvedProfile) -> Dict[Tuple[str, str], Set[str]]:
    """Give, by content-type and name, the keys of the modules of a resolved profile that define the name. An amendment defines none."""
    found: Dict[Tuple[str, str], Set[str]] = {}
    for content_type in gather_content(resolved.modules, resolved.limits, known_brands_of(resolved.modules), Issues()).values():
        if content_type.name == AMENDMENTS_TYPE:
            continue
        for entry in (*content_type.entries.values(), *content_type.replaced):
            for name in (entry.name, *(part_name(entry.name, skill) for skill in entry.fields.get(SKILLS_FIELD) or ())):
                found.setdefault((content_type.name, name), set()).add(entry.module)
    return found


def with_every_feature(modules: Sequence[LoadedModule]) -> List[LoadedModule]:
    """Give the modules with each of their features on."""
    return [replace(module, settings={**module.settings, FEATURES_KEY: dict.fromkeys(module.declaration.features, True)}) for module in modules]


def hand_phase_facts(resolved: ResolvedProfile, engine_root: Path, brand: str, running: str) -> SessionFacts:
    """Run the hand phase of a wiring of a profile for a brand on a platform, which writes nothing, and give the wiring's facts with what the modules handed."""
    issues = Issues()
    folder = Path(resolved.profile.folder)
    places = places_of(folder, engine_root, {module.key: Path(module.folder) for module in resolved.modules})
    wirings = load_wiring(resolved.modules, brand, issues)
    content = routed_entries(gather_content(resolved.modules, resolved.limits, known_brands_of(resolved.modules), issues), brand, running)
    facts = build_session_facts(resolved, places, str(folder), brand, running, stated_amendments(wirings), content, issues)
    PhaseRunner(wirings, resolved.modules, facts, Writer(folder, dry_run=True, brand=brand)).run(PHASE_HAND)
    return facts


def skill_links(resolved: ResolvedProfile, engine_root: Path, brands: Sequence[str]) -> Tuple[SessionFacts, Dict[str, Set[str]]]:
    """Give the facts of a hand phase of the first brand on this machine with every feature on, and each name that a link to a skill may name with the keys of the modules that bring it: the skills handed for any of the brands on any platform, and each entry whose name is its skill's, also one routed elsewhere."""
    every = with_every_feature(resolved.modules)
    everything, running = replace(resolved, modules=every), machine_platform(platform.system())
    facts_by_route = {(brand, system): hand_phase_facts(everything, engine_root, brand, system) for brand in brands or ("",) for system in PLATFORMS}
    facts = facts_by_route[(next(iter(brands), ""), running)]
    found: Dict[str, Set[str]] = {}
    for handed in facts_by_route.values():
        for skill in read_skills(handed.handoffs.get_with_modules(SKILL), {module.key for module in every}, Issues()):
            found.setdefault(skill.name, set()).add(skill.module)
    for content_type in gather_content(every, resolved.limits, known_brands_of(every), Issues()).values():
        if content_type.name == DEFAULT_CONTENT_TYPE or content_type.on_demand:
            for entry in (*content_type.entries.values(), *content_type.replaced):
                found.setdefault(entry.name, set()).add(entry.module)
    return facts, found
