"""One wiring run for one profile and one brand, with a project's profile laid over it when given: it writes the wired folder `<launched profile>/.local/wired/<brand>/`, or `<launched profile>/.local/projects/<project key>/wired/<brand>/` with a project's profile, and nothing into a project."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.connectors.phases import PhaseRunner
from baseline.connectors.session_context import Handoffs, SessionFacts, build_session_facts
from baseline.connectors.wiring_load import (
    PHASE_HAND,
    PHASE_LAST,
    PHASE_READ,
    PHASE_WRITE,
    SHARED_FOLDER_NAME,
    WIRING_FOLDER_NAME,
    ModuleWiring,
    brand_problem,
    load_wiring,
    stated_amendments,
    stated_content_steps,
)
from baseline.content.entry import Entry, entry_source
from baseline.content.gather import ContentType, gather_content
from baseline.content.route import routed_entries
from baseline.content.steps import ContentStep, ModuleSettings, order_steps, run_steps_on_content, settings_by_module
from baseline.contributions.collect import (
    COLLECTED_FORMS,
    AlwaysOnPiece,
    HandedContributions,
    HandedValue,
    OnDemandPiece,
    always_on_source,
    collect_on_demand,
    collect_procedures,
    join_always_on,
    on_demand_pieces,
    ordered_always_on,
    prepare_always_on,
    prepare_on_demand_pieces,
    prepare_procedures,
    read_handed_contributions,
)
from baseline.contributions.procedures import PROCEDURES_FOLDER_NAME, Procedure, check_procedure_names, gather_procedures
from baseline.file_names import BASELINE_FOLDER_NAME, IGNORE_FILE_NAME, LAUNCH_FACTS_FILE_NAME
from baseline.issues.issues import Issues, module_texts
from baseline.launching.launch_facts import LAUNCH_FACTS_HANDOFF, LaunchFacts, read_launch_facts
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.resolve import ResolvedProfile, resolve_profile
from baseline.wired_folder.location import wired_folder_of
from baseline.wired_folder.places import Places, places_of, write_places
from baseline.wired_folder.writer import Change, Writer
from lib.documents.markers import map_texts
from lib.files.files import render_json_object
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Contributions:
    """What the write phase receives, each text after the content steps: the procedures by name, the always-on text, the pieces of content loaded on demand, the routed content by content-type, and the pieces of the always-on text in its order, each with its module and its content-type, so that each can be measured. The items that a later module replaced come last: the procedures and the routed content as gathered or handed, before the content steps, and the pieces loaded on demand as the content steps left them. A connector that lists what was replaced reads them."""

    procedures: Mapping[str, Procedure]
    always_on: str
    on_demand: Tuple[OnDemandPiece, ...]
    content: Mapping[str, Tuple[Entry, ...]]
    always_on_pieces: Tuple[AlwaysOnPiece, ...] = ()
    replaced_procedures: Tuple[Procedure, ...] = ()
    replaced_on_demand: Tuple[OnDemandPiece, ...] = ()
    replaced_content: Mapping[str, Tuple[Entry, ...]] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True)
class WireProfileResult:
    """What one wiring run did: its issues, the changes of the wired folder, the launch facts that the brand's wiring handed or None, the wired folder, and the resolved profile."""

    issues: Issues
    changes: List[Change]
    launch_facts: Optional[LaunchFacts]
    wired_folder: Path
    resolved: ResolvedProfile


# CONSTANTS ---------------------------------------------------------------- #

# The name under which the baseline's own files of a wired folder are logged.
BASELINE_SOURCE = BASELINE_FOLDER_NAME
PLACES_CONNECTOR = "places"
LAUNCH_FACTS_CONNECTOR = "launch_facts"
IGNORE_FILE_CONNECTOR = "ignore_file"

# The text of the ignore file of a wired folder, after its mark: everything in the folder is ignored.
IGNORE_ALL_TEXT = "*\n"

# HELPERS ---------------------------------------------------------------- #


def known_brands_of(modules: Sequence[Any]) -> List[str]:
    """List the brands that the loaded modules have wiring for: the names of their `wiring/<brand>/` folders, never `shared`, each once in load order."""
    brands: Dict[str, None] = {}
    for module in modules:
        folder = Path(module.folder) / WIRING_FOLDER_NAME
        if not folder.is_dir():
            continue
        for item in sorted(folder.iterdir(), key=lambda path: path.name):
            if item.is_dir() and item.name != SHARED_FOLDER_NAME and is_valid_path_name(item.name):
                brands[item.name] = None
    return list(brands)


def _places_of(resolved: ResolvedProfile, engine_root: str) -> Places:
    """Give the places of the run: the launched profile, the project's profile when laid over, the engine, and each loaded module."""
    project = resolved.project_profile
    return places_of(
        Path(resolved.profile.folder),
        Path(engine_root),
        {module.key: Path(module.folder) for module in resolved.modules},
        Path(project.folder) if project is not None else None,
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


def _check_names_in_content(content: Mapping[str, Sequence[Entry]], procedures: Mapping[str, Procedure], issues: Issues) -> None:
    """Warn about each procedure name that a text of the routed content states and no loaded module brings."""
    for content_type, entries in content.items():
        for entry in entries:
            source = entry_source(issues.module_source(entry.module), content_type, entry.name)

            def check(text: str) -> str:
                check_procedure_names(text, procedures, source, issues)
                return text

            map_texts(entry.fields, check)


def check_named_procedures(procedures: Mapping[str, Procedure], handed: HandedContributions, content: Mapping[str, Sequence[Entry]], issues: Issues) -> None:
    """Warn about each procedure name that a text states and no loaded module brings: in the procedures, the handed pieces of the always-on text and loaded on demand, and the routed content."""
    for name, procedure in procedures.items():
        source = f"{issues.module_source(procedure.module)} {PROCEDURES_FOLDER_NAME}/{name}"
        check_procedure_names(procedure.description + "\n" + procedure.body, procedures, source, issues)
    for piece in handed.always_on:
        check_procedure_names(piece.text, procedures, always_on_source(issues.module_source(piece.module)), issues)
    for item in handed.on_demand:
        check_procedure_names(item.description + "\n" + item.body, procedures, entry_source(issues.module_source(item.module), item.content_type, item.name), issues)
    _check_names_in_content(content, procedures, issues)


def build_contributions(
    procedures: Mapping[str, Procedure],
    handed: HandedContributions,
    content_types: Mapping[str, ContentType],
    content: Mapping[str, Sequence[Entry]],
    steps: List[ContentStep],
    facts: SessionFacts,
    settings: ModuleSettings,
    replaced_procedures: Sequence[Procedure],
) -> Contributions:
    """Run the content steps once over each text (the procedures, the pieces of the always-on text, the handed pieces loaded on demand, and the routed content), and give the contributions of the write phase. The items that a later module replaced pass through as they are."""
    issues = facts.issues
    prepared_content = run_steps_on_content(steps, content, facts, settings, issues)
    always_on = ordered_always_on(prepare_always_on(handed.always_on, steps, facts, settings, issues))
    gathered = on_demand_pieces(content_types, prepared_content, issues)
    handed_pieces = prepare_on_demand_pieces(handed.on_demand, steps, facts, settings, issues)
    replaced_pieces: List[OnDemandPiece] = []
    return Contributions(
        procedures=MappingProxyType(prepare_procedures(procedures, steps, facts, settings, issues)),
        always_on=join_always_on(always_on),
        on_demand=tuple(collect_on_demand(gathered, handed_pieces, [module.key for module in facts.modules], replaced_pieces)),
        content=MappingProxyType({name: tuple(entries) for name, entries in prepared_content.items()}),
        always_on_pieces=tuple(always_on),
        replaced_procedures=tuple(replaced_procedures),
        replaced_on_demand=tuple(replaced_pieces),
        replaced_content=MappingProxyType({name: tuple(content_type.replaced) for name, content_type in content_types.items() if content_type.replaced}),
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
    """Write the ignore file that keeps everything in the wired folder out of version control, the places file, and the launch facts file when the brand's wiring handed usable launch facts."""
    writer.for_connector(BASELINE_SOURCE, IGNORE_FILE_CONNECTOR).write(IGNORE_FILE_NAME, IGNORE_ALL_TEXT)
    write_places(writer.for_connector(BASELINE_SOURCE, PLACES_CONNECTOR), places)
    if launch_value is not None:
        writer.for_connector(BASELINE_SOURCE, LAUNCH_FACTS_CONNECTOR).write(LAUNCH_FACTS_FILE_NAME, render_json_object(launch_value))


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
    content_types = gather_content(resolved.modules, known_brands_of(resolved.modules), issues)
    routed = routed_entries(content_types, brand, platform)
    facts = build_session_facts(resolved, places, str(writer.wired_folder), brand, platform, stated_amendments(wirings), routed, issues)
    steps = order_steps(stated_content_steps(wirings), issues)

    # Hand Phase And Contributions //

    runner = PhaseRunner(wirings, resolved.modules, facts, writer)
    runner.run(PHASE_HAND)
    collected = handed_after_hand_phase(facts.handoffs)
    handed = read_handed_contributions(collected, [module.key for module in resolved.modules], issues)
    replaced_procedures: List[Procedure] = []
    gathered_procedures = gather_procedures(resolved.modules, issues, replaced_procedures)
    procedures = collect_procedures(gathered_procedures, handed.procedures, [module.key for module in resolved.modules], replaced_procedures)
    check_named_procedures(procedures, handed, routed, issues)
    contributions = build_contributions(procedures, handed, content_types, routed, steps, facts, settings_by_module(resolved.modules), replaced_procedures)

    # Read, Write, And Last Phases //

    runner.run(PHASE_READ)
    runner.run(PHASE_WRITE, contributions)
    runner.run(PHASE_LAST)
    report_late_handed(facts.handoffs, collected, issues)
    launch_facts, launch_value = handed_launch_facts(facts.handoffs, issues)
    write_baseline_files(writer, places, launch_value)
    runner.finish()
    changes = writer.finish(issues)
    return WireProfileResult(issues, changes, launch_facts, wired_folder, resolved)
