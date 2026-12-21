"""One wiring run for one profile and one brand, with a project's profile laid over it when given: it writes the wired folder `<launched profile>/.local/wired/<brand>/<profile name or project profile's name>/` and nothing into a project."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.connectors.phases import PhaseRunner
from baseline.connectors.session_context import Handoffs, NotedContent, SessionFacts, build_session_facts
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
from baseline.content.gather import ContentType, gather_content, handler_limits
from baseline.content.route import routed_entries
from baseline.content.steps import ContentStep, map_texts, order_steps, run_steps_on_content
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
from baseline.file_names import LAUNCH_FACTS_FILE_NAME, PROFILE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.launch_facts import LAUNCH_FACTS_HANDOFF, LaunchFacts, read_launch_facts
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.resolve import ResolvedProfile, resolve_profile
from baseline.wired_folder.location import wired_folder_of
from baseline.wired_folder.places import Places, places_of, write_places
from baseline.wired_folder.writer import Change, Writer
from lib.files.files import render_json_object
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Contributions:
    """What the write phase receives, each text after the content steps: the procedures by name, the always-on text, the pieces of content loaded on demand, the routed content by content-type, whose reads are noted with those of the routed content of every phase, and the pieces of the always-on text in its order, each with its module and its content-type, so that each can be measured."""

    procedures: Mapping[str, Procedure]
    always_on: str
    on_demand: Tuple[OnDemandPiece, ...]
    content: Mapping[str, Tuple[Entry, ...]]
    always_on_pieces: Tuple[AlwaysOnPiece, ...] = ()


class ReadContributions:
    """The contributions as the connectors of the write phase see them: each kind that a connector reads is noted. The content notes each content-type read on its own."""

    def __init__(self, contributions: Contributions) -> None:
        self.contributions = contributions
        self.read_kinds: Set[str] = set()

    def __getattr__(self, kind: str) -> Any:
        """Give one kind of the contributions and note it as read."""
        value = getattr(self.contributions, kind)
        self.read_kinds.add(kind)
        return value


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
BASELINE_SOURCE = "baseline"
PLACES_CONNECTOR = "places"
LAUNCH_FACTS_CONNECTOR = "launch_facts"

# Kinds of the contributions that are a view of another kind: either one read counts as both read.
CONTRIBUTION_VIEWS = {"always_on_pieces": "always_on"}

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
        {module.name: Path(module.folder) for module in resolved.modules},
        Path(project.folder) if project is not None else None,
    )


def wired_name_problem(resolved: ResolvedProfile) -> Optional[str]:
    """Say why the name of the launched profile, or of the project's profile laid over it, cannot name a wired folder, or give None."""
    for label, profile in (("profile", resolved.profile), ("project's profile", resolved.project_profile)):
        if profile is not None and not is_valid_path_name(profile.name):
            return f"the {label} {profile.folder} has the name {profile.name!r}, which cannot name a wired folder: it must be lowercase letters and digits joined by single hyphens"
    return None


def _wired_folder(resolved: ResolvedProfile, brand: str) -> Path:
    """Give the run's wired folder inside the launched profile's folder."""
    project = resolved.project_profile
    return wired_folder_of(Path(resolved.profile.folder), brand, resolved.profile.name, project.name if project is not None else None)


def _same_project_folder(first: Optional[str], second: Optional[str]) -> bool:
    """Tell whether two project's profile folders are one, however each is reached, `None` standing for no project's profile."""
    if first is None or second is None:
        return first is None and second is None
    return os.path.realpath(first) == os.path.realpath(second)


def _project_label(folder: Optional[str]) -> str:
    """Name what a wired folder was wired for: a project's profile folder, or the launched profile alone."""
    return folder if folder is not None else "the launched profile alone"


def report_shared_wired_folder(writer: Writer, issues: Issues) -> None:
    """Warn once when the wired folder's last log was written for another project's profile folder, since one name then shares one wired folder."""
    previous = writer.previous_log
    current = writer.log.project_profile_folder
    if previous is None or _same_project_folder(previous.project_profile_folder, current):
        return
    issues.add(
        BASELINE_SOURCE,
        f"the wired folder {writer.wired_folder} was last wired for {_project_label(previous.project_profile_folder)} and now for {_project_label(current)}, "
        f"which share its name: give one project's profile its own name in its {PROFILE_FILE_NAME}",
    )


def handed_after_hand_phase(handoffs: Handoffs) -> Dict[str, List[HandedValue]]:
    """Give the values handed so far under each form that the baseline collects, with the module that handed each."""
    return {name: handoffs.get_with_modules(name) for name in COLLECTED_FORMS}


def report_late_handed(handoffs: Handoffs, collected: Mapping[str, Sequence[HandedValue]], issues: Issues) -> None:
    """Warn once per module and form for the values handed after the hand phase, which the baseline did not collect."""
    for name in COLLECTED_FORMS:
        late = handoffs.get_with_modules(name)[len(collected.get(name, ())) :]
        for module in dict.fromkeys(module for _value, module in late):
            issues.add(f"module {module}", f"handed {name} after the hand phase, so it is not collected")


def _check_names_in_content(content: Mapping[str, Sequence[Entry]], procedures: Mapping[str, Procedure], issues: Issues) -> None:
    """Warn about each procedure name that a text of the routed content states and no loaded module brings."""
    for content_type, entries in content.items():
        for entry in entries:
            source = entry_source(entry.module, content_type, entry.name)

            def check(text: str) -> str:
                check_procedure_names(text, procedures, source, issues)
                return text

            map_texts(entry.fields, check)


def check_named_procedures(procedures: Mapping[str, Procedure], handed: HandedContributions, content: Mapping[str, Sequence[Entry]], issues: Issues) -> None:
    """Warn about each procedure name that a text states and no loaded module brings: in the procedures, the handed pieces of the always-on text and loaded on demand, and the routed content."""
    for name, procedure in procedures.items():
        source = f"module {procedure.module} {PROCEDURES_FOLDER_NAME}/{name}"
        check_procedure_names(procedure.description + "\n" + procedure.body, procedures, source, issues)
    for piece in handed.always_on:
        check_procedure_names(piece.text, procedures, always_on_source(piece.module), issues)
    for item in handed.on_demand:
        check_procedure_names(item.description + "\n" + item.body, procedures, entry_source(item.module, item.content_type, item.name), issues)
    _check_names_in_content(content, procedures, issues)


def build_contributions(
    procedures: Mapping[str, Procedure],
    handed: HandedContributions,
    content_types: Mapping[str, ContentType],
    content: Mapping[str, Sequence[Entry]],
    steps: List[ContentStep],
    facts: SessionFacts,
) -> Contributions:
    """Run the content steps once over each text (the procedures, the pieces of the always-on text, the handed pieces loaded on demand, and the routed content), and give the contributions of the write phase."""
    issues = facts.issues
    prepared_content = run_steps_on_content(steps, content, facts, issues)
    always_on = ordered_always_on(prepare_always_on(handed.always_on, steps, facts, issues))
    gathered = on_demand_pieces(content_types, prepared_content, issues)
    handed_pieces = prepare_on_demand_pieces(handed.on_demand, steps, facts, issues)
    return Contributions(
        procedures=MappingProxyType(prepare_procedures(procedures, steps, facts, issues)),
        always_on=join_always_on(always_on),
        on_demand=tuple(collect_on_demand(gathered, handed_pieces, [module.name for module in facts.modules])),
        content=facts.content.sharing_reads({name: tuple(entries) for name, entries in prepared_content.items()}),
        always_on_pieces=tuple(always_on),
    )


def report_unread_contributions(read: ReadContributions, content: NotedContent, content_types: Mapping[str, ContentType], issues: Issues) -> None:
    """Warn once per kind of contribution that holds something and that no connector of the write phase read. A kind that is a view of another is reported as that one. The content is reported once, naming each content-type that holds entries and that no connector read in any phase, and content of a type loaded on demand is left to the warning of its pieces."""
    contributions = read.contributions
    read_kinds = set(read.read_kinds) | {CONTRIBUTION_VIEWS[kind] for kind in read.read_kinds if kind in CONTRIBUTION_VIEWS}
    kinds = [kind.name for kind in dataclasses.fields(Contributions) if kind.name != "content" and kind.name not in CONTRIBUTION_VIEWS]
    unread = [kind for kind in kinds if getattr(contributions, kind) and kind not in read_kinds]
    for kind in unread:
        issues.add(f"contribution {kind}", "no loaded module reads it, so it is ignored")
    read_types = content.read_types()
    left = [name for name, entries in content.unnoted().items() if entries and name not in read_types and not content_types[name].on_demand]
    if left:
        issues.add("contribution content", f"no loaded module reads the content of {', '.join(left)}, so it is ignored")


def handed_launch_facts(handoffs: Handoffs, issues: Issues) -> Tuple[Optional[LaunchFacts], Optional[dict]]:
    """Read the launch facts that the modules handed: the last usable value wins, and each unusable one or a second module is an issue. Gives the facts and the handed value."""
    handed = handoffs.get_with_modules(LAUNCH_FACTS_HANDOFF)
    found: Tuple[Optional[LaunchFacts], Optional[dict]] = (None, None)
    for value, module in handed:
        facts, problem = read_launch_facts(value)
        if facts is None:
            issues.add(f"module {module}", f"the launch facts are not used: {problem}")
            continue
        found = (facts, value)
    modules = list(dict.fromkeys(module for _value, module in handed))
    if len(modules) > 1:
        issues.add(f"handoff {LAUNCH_FACTS_HANDOFF}", f"handed by {', '.join(modules)}, so the last usable one is used")
    return found


def write_baseline_files(writer: Writer, places: Places, launch_value: Optional[dict]) -> None:
    """Write the places file, and the launch facts file when the brand's wiring handed usable launch facts."""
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
    project_profile_folder: Optional[str] = None,
    dry_run: bool = False,
) -> WireProfileResult:
    """Wire one profile for one brand, with a project's profile laid over it when given, and give what the run did. Raises ValueError for a brand or a profile's name that cannot name a wired folder, or an unusable version file of the engine."""
    problem = brand_problem(brand)
    if problem is not None:
        raise ValueError(problem)
    issues = Issues()

    # Profile, Wiring, And Content //

    resolved = resolve_profile(os.path.abspath(profile_folder), project_profile_folder, stock_profile_folder, home_folder, engine_root, read_engine_version(engine_root), issues)
    name_problem = wired_name_problem(resolved)
    if name_problem is not None:
        raise ValueError(name_problem)
    wired_folder = _wired_folder(resolved, brand)
    project = resolved.project_profile
    writer = Writer(
        wired_folder,
        dry_run=dry_run,
        brand=brand,
        profile=resolved.profile.name,
        project_profile=project.name if project is not None else None,
        project_profile_folder=project.folder if project is not None else None,
    )
    report_shared_wired_folder(writer, issues)
    places = _places_of(resolved, engine_root)
    wirings: List[ModuleWiring] = load_wiring(resolved.modules, brand, issues)
    content_types = gather_content(resolved.modules, known_brands_of(resolved.modules), issues, handler_limits(resolved.modules))
    routed = routed_entries(content_types, brand, platform)
    facts = build_session_facts(resolved, places, str(writer.wired_folder), brand, platform, stated_amendments(wirings), routed, issues)
    steps = order_steps(stated_content_steps(wirings), issues)

    # Hand Phase And Contributions //

    runner = PhaseRunner(wirings, resolved.modules, facts, writer)
    runner.run(PHASE_HAND)
    collected = handed_after_hand_phase(facts.handoffs)
    handed = read_handed_contributions(collected, [module.name for module in resolved.modules], issues)
    procedures = collect_procedures(gather_procedures(resolved.modules, issues), handed.procedures, [module.name for module in resolved.modules])
    check_named_procedures(procedures, handed, routed, issues)
    contributions = build_contributions(procedures, handed, content_types, routed, steps, facts)

    # Read, Write, And Last Phases //

    runner.run(PHASE_READ)
    read_contributions = ReadContributions(contributions)
    runner.run(PHASE_WRITE, read_contributions)
    report_unread_contributions(read_contributions, facts.content, content_types, issues)
    runner.run(PHASE_LAST)
    report_late_handed(facts.handoffs, collected, issues)
    launch_facts, launch_value = handed_launch_facts(facts.handoffs, issues)
    write_baseline_files(writer, places, launch_value)
    runner.finish()
    changes = writer.finish(issues)
    return WireProfileResult(issues, changes, launch_facts, wired_folder, resolved)
