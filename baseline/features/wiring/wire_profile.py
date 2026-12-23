"""One wiring run for one profile and one brand, with a project's profile laid over it when given: it writes the wired folder `<launched profile>/.local/ai/<brand>/`, or `<launched profile>/.local/projects/<project key>/ai/<brand>/` with a project's profile, and nothing into a project."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.amendments.amendments import TextAmendments
from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.wiring.phases import PhaseRunner
from baseline.features.wiring.session_context import Handoffs, SessionFacts, build_session_facts
from baseline.features.wiring.wiring_load import (
    PHASE_HAND,
    PHASE_LAST,
    PHASE_MEASURE,
    PHASE_READ,
    PHASE_WRITE,
    ModuleWiring,
    brand_problem,
    features_on,
    load_wiring,
    stated_amendments,
    stated_content_steps,
    wiring_brands,
)
from baseline.features.content.collect import (
    COLLECTED_FORMS,
    HandedValue,
    SessionTexts,
    collect_skills,
    on_demand_skills,
    ordered_always_on,
    prepare_always_on,
    prepare_skill,
    read_always_on_pieces,
    read_skills,
    with_added_chars,
    with_entry_texts,
)
from baseline.features.content.entry import Entry
from baseline.features.content.gather import ContentType, gather_content
from baseline.features.content.route import routed_entries
from baseline.features.content.steps import ContentStep, StepRun, ordered_steps
from baseline.file_names import BASELINE_FOLDER_NAME, LAUNCH_FACTS_PATH
from baseline.features.issues.issues import Issues, module_texts
from baseline.features.launching.launch_facts import LAUNCH_FACTS_HANDOFF, LaunchFacts, read_launch_facts
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.profiles.load_order import FIELD_PATH
from baseline.features.profiles.resolve import ResolvedProfile, resolve_profile
from baseline.features.wired_folder.location import wired_folder_of
from baseline.features.wired_folder.places import Places, places_of, write_places
from baseline.features.wired_folder.writer import Change, Writer
from lib.files.files import render_json_object
from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class WireProfileResult:
    """What one wiring run did: its issues, the changes of the wired folder, the launch facts that the brand's wiring handed or None, the wired folder, the resolved profile, and the amendments that changed no text."""

    issues: Issues
    changes: List[Change]
    launch_facts: Optional[LaunchFacts]
    wired_folder: Path
    resolved: ResolvedProfile
    unapplied_amendments: List[str]


# CONSTANTS ---------------------------------------------------------------- #

# The name under which the baseline's own files of a wired folder are logged.
BASELINE_SOURCE = BASELINE_FOLDER_NAME
PLACES_CONNECTOR = "places"
LAUNCH_FACTS_CONNECTOR = "launch_facts"

# HELPERS ---------------------------------------------------------------- #


def known_brands_of(modules: Sequence[Any]) -> List[str]:
    """List the brands that the features that are on of the loaded modules have wiring for, each once in load order."""
    return list(dict.fromkeys(brand for module in modules for brand in wiring_brands(module.folder, features_on(module))))


def _places_of(resolved: ResolvedProfile, engine_root: str) -> Places:
    """Give the places of the run: the launched profile, the project's profile when laid over, the engine, each loaded module, and the modules named that are not the project's own, which the project's profile was the first to name from outside the launched profile's chain."""
    project = resolved.project_profile
    own_file = project.file if project is not None and project.file not in {profile.file for profile in resolved.chain} else None
    launched_folders = {path_key(entry.path): Path(entry.path) for entry in resolved.named if own_file is None or entry.sources.get(FIELD_PATH) != own_file}
    return places_of(
        Path(resolved.profile.folder),
        Path(engine_root),
        {module.key: Path(module.folder) for module in resolved.modules},
        Path(project.folder) if project is not None else None,
        launched_folders=launched_folders,
    )


def _wired_folder(resolved: ResolvedProfile, brand: str) -> Path:
    """Give the run's wired folder inside the launched profile's folder, by the folder of the project's profile when one is laid over."""
    project = resolved.project_profile
    return wired_folder_of(Path(resolved.profile.folder), brand, project.folder if project is not None else None)


def handed_after_hand_phase(handoffs: Handoffs) -> Dict[str, List[HandedValue]]:
    """Give the values handed so far under each form that the baseline collects, with the module that handed each."""
    return {name: handoffs.get_with_modules(name) for name in COLLECTED_FORMS}


def report_late_handed(handoffs: Handoffs, collected: Mapping[str, Sequence[HandedValue]], issues: Issues) -> None:
    """Warn once per module and form for the values handed after the hand phase, which the baseline did not collect."""
    for name in COLLECTED_FORMS:
        late = handoffs.get_with_modules(name)[len(collected.get(name, ())) :]
        for module in dict.fromkeys(module for _value, module in late):
            issues.add(issues.module_source(module), f"handed {name} after the hand phase, so it is not collected")


def session_texts(
    collected: Mapping[str, Sequence[HandedValue]],
    content_types: Mapping[str, ContentType],
    content: Mapping[str, Sequence[Entry]],
    steps: Sequence[ContentStep],
    facts: SessionFacts,
    settings: Mapping[str, Mapping[str, Any]],
    added_chars: Mapping[str, int] = MappingProxyType({}),
) -> SessionTexts:
    """Give the texts of the session from the values that the modules handed and the routed content, with the content steps run once over each text. Each entry of a content-type loaded on demand is a skill too, a later module winning over a handed skill of its name. `added_chars` is the view of how many characters the amendments added to each text, which the steps fill as they run."""
    issues = facts.issues
    load_order = [module.key for module in facts.modules]
    gathered = on_demand_skills([name for name, content_type in content_types.items() if content_type.on_demand], content, issues)
    skills, replaced = collect_skills([*(skill for skill, _position in gathered), *read_skills(collected[SKILL], load_order, issues)], load_order, issues)
    pieces = read_always_on_pieces(collected[ALWAYS_ON_TEXT], load_order, issues)
    run = StepRun(steps, issues, settings, MappingProxyType(skills), facts)
    stepped = run.on_content(content)
    # The texts of an entry on demand have passed the steps with its content, so its skill takes them from there.
    entries = {id(skill): stepped[skill.content_type][position] for skill, position in gathered}
    prepared = {name: with_entry_texts(skill, entries[id(skill)]) if id(skill) in entries else prepare_skill(skill, run) for name, skill in skills.items()}
    always_on_pieces = tuple(ordered_always_on(prepare_always_on(piece, run) for piece in pieces))
    # Read only here, since a number is known once the steps have run on its text.
    added = MappingProxyType(dict(added_chars))
    return SessionTexts(
        skills=MappingProxyType({name: with_added_chars(skill, added) for name, skill in prepared.items()}),
        always_on_pieces=always_on_pieces,
        content=MappingProxyType({name: tuple(entries) for name, entries in stepped.items()}),
        replaced_skills=tuple(replaced),
        replaced_content=MappingProxyType({name: tuple(content_type.replaced) for name, content_type in content_types.items() if content_type.replaced}),
        added_chars=added,
    )


def handed_launch_facts(handoffs: Handoffs, issues: Issues) -> Tuple[Optional[LaunchFacts], Optional[dict]]:
    """Read the launch facts that the modules handed: the last usable value wins, and each unusable one or a second module is an issue. Gives the facts and the handed value."""
    handed = handoffs.get_with_modules(LAUNCH_FACTS_HANDOFF)
    found: Tuple[Optional[LaunchFacts], Optional[dict]] = (None, None)
    for value, module in handed:
        facts, problem = read_launch_facts(value)
        if facts is None:
            issues.add(issues.module_source(module), f"the launch facts are not used: {problem}")
            continue
        found = (facts, value)
    modules = list(dict.fromkeys(module for _value, module in handed))
    if len(modules) > 1:
        issues.add(f"handoff {LAUNCH_FACTS_HANDOFF}", f"handed by {', '.join(issues.module_source(module) for module in modules)}, so the last usable one is used")
    return found


def write_baseline_files(writer: Writer, places: Places, launch_value: Optional[dict]) -> None:
    """Write the places file and the launch facts file when the brand's wiring handed usable launch facts."""
    write_places(writer.for_connector(BASELINE_SOURCE, PLACES_CONNECTOR), places)
    if launch_value is not None:
        writer.for_connector(BASELINE_SOURCE, LAUNCH_FACTS_CONNECTOR).write(LAUNCH_FACTS_PATH, render_json_object(launch_value))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def wire_profile(
    profile_folder: str,
    brand: str,
    *,
    engine_root: str,
    stock_profile_folder: str,
    home_folder: str,
    platform: str,
    environ: Mapping[str, str],
    project_profile_folder: Optional[str] = None,
    dry_run: bool = False,
) -> WireProfileResult:
    """Wire one profile for one brand, with a project's profile laid over it when given, and give what the run did. Raises ValueError for a brand that cannot name a wired folder, or an unusable version file of the engine."""
    problem = brand_problem(brand)
    if problem is not None:
        raise ValueError(problem)
    issues = Issues()

    # Profile, Wiring, And Content //

    resolved = resolve_profile(os.path.abspath(profile_folder), project_profile_folder, stock_profile_folder, home_folder, engine_root, read_engine_version(engine_root), issues, environ=environ)
    issues.name_modules(resolved.modules)
    wired_folder = _wired_folder(resolved, brand)
    project = resolved.project_profile
    writer = Writer(
        wired_folder,
        dry_run=dry_run,
        brand=brand,
        profile=resolved.profile.name,
        project_profile=project.name if project is not None else None,
        project_profile_folder=project.folder if project is not None else None,
        module_texts=module_texts(resolved.modules),
    )
    places = _places_of(resolved, engine_root)
    wirings: List[ModuleWiring] = load_wiring(resolved.modules, brand, issues)
    content_types = gather_content(resolved.modules, resolved.limits, known_brands_of(resolved.modules), issues)
    routed = routed_entries(content_types, brand, platform)
    facts = build_session_facts(resolved, places, str(writer.wired_folder), brand, platform, stated_amendments(wirings), routed, issues)
    amendments = TextAmendments(routed.get(AMENDMENTS_TYPE, ()))
    steps = ordered_steps(amendments.amend_text, stated_content_steps(wirings))

    # Hand Phase And Texts //

    runner = PhaseRunner(wirings, resolved.modules, facts, writer)
    runner.run(PHASE_HAND)
    collected = handed_after_hand_phase(facts.handoffs)
    settings = {module.key: module.settings for module in resolved.modules}
    texts = session_texts(collected, content_types, routed, steps, facts, settings, amendments.added_chars)
    writer.log.unapplied_amendments = amendments.unapplied()

    # Read, Write, Last, And Measure Phases //

    runner.run(PHASE_READ)
    runner.run(PHASE_WRITE, texts)
    runner.run(PHASE_LAST)
    runner.run(PHASE_MEASURE)
    report_late_handed(facts.handoffs, collected, issues)
    launch_facts, launch_value = handed_launch_facts(facts.handoffs, issues)
    write_baseline_files(writer, places, launch_value)
    runner.finish()
    changes = writer.finish(issues)
    return WireProfileResult(issues, changes, launch_facts, wired_folder, resolved, writer.log.unapplied_amendments)
