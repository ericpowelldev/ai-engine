"""The context a connector receives: the facts the baseline knows of the session with the routed content, the connector's own writer and options, the handoffs between modules, and the amender."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.connectors.wiring_load import PHASE_LAST, PHASE_WRITE
from baseline.content.entry import Entry
from baseline.issues.issues import Issues
from baseline.profiles.resolve import LoadedModule, ResolvedEnvs, ResolvedProfile
from baseline.wired_folder.places import Places
from baseline.wired_folder.writer import ConnectorWriter, MeasuredLoad, Writer

# TYPES ---------------------------------------------------------------- #

# A check of an amended value: it gives the problem with the value, or an empty text.
AmendCheck = Callable[[Any], str]

# The routed content as connectors see it: the entries of each content-type, in load order.
RoutedContent = Mapping[str, Tuple[Entry, ...]]


class NotedContent(Mapping):
    """Entries by content-type, read-only, that note each content-type whose entries are read. Asking whether a content-type is there, or listing the content-types, notes nothing."""

    def __init__(self, entries: Mapping[str, Tuple[Entry, ...]], read_types: Optional[Set[str]] = None) -> None:
        self._entries: Mapping[str, Tuple[Entry, ...]] = MappingProxyType(dict(entries))
        self._read_types: Set[str] = set() if read_types is None else read_types

    def __getitem__(self, content_type: str) -> Tuple[Entry, ...]:
        """Give the entries of a content-type and note it as read."""
        entries = self._entries[content_type]
        self._read_types.add(content_type)
        return entries

    def __contains__(self, content_type: object) -> bool:
        return content_type in self._entries

    def __iter__(self) -> Iterator[str]:
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def unnoted(self) -> Mapping[str, Tuple[Entry, ...]]:
        """Give the entries by content-type without noting any read, for the baseline's own checks."""
        return self._entries

    def read_types(self) -> FrozenSet[str]:
        """Give the content-types whose entries were read so far."""
        return frozenset(self._read_types)

    def sharing_reads(self, entries: Mapping[str, Tuple[Entry, ...]]) -> "NotedContent":
        """Give other entries by content-type whose reads are noted together with this one's."""
        return NotedContent(entries, self._read_types)


@dataclass(frozen=True)
class ProfileFacts:
    """A profile as a connector sees it: its name and its folder."""

    name: str
    folder: str


@dataclass(frozen=True)
class ModuleFacts:
    """A loaded module as a connector sees it: its entry's name and its folder."""

    name: str
    folder: str


class SessionEnvs:
    """The envs of a session without the values of the secret ones, with a way to tell that a name is secret."""

    def __init__(self, values: Mapping[str, str], secret_names: FrozenSet[str]) -> None:
        self.values: Mapping[str, str] = MappingProxyType({name: value for name, value in values.items() if name not in secret_names})
        self._secret_names = frozenset(secret_names)

    def is_secret(self, name: str) -> bool:
        """Tell whether an env is a secret, whose value no connector receives."""
        return name in self._secret_names


class Handoffs:
    """Values that connectors hand to other connectors by name, each with the module that handed it. It notes which names are read, and which names some module handed as more than an offer."""

    def __init__(self) -> None:
        self._values: Dict[str, List[Tuple[Any, str]]] = {}
        self._read: set = set()
        self._expected: set = set()

    def hand(self, name: str, value: Any, module: str, offer: bool = False) -> None:
        """Hand a value under a name for the module that hands it. An offer is a value for a reader that may be absent, so it is no problem when no connector reads it."""
        self._values.setdefault(name, []).append((value, module))
        if not offer:
            self._expected.add(name)

    def get(self, name: str) -> List[Any]:
        """Read every value handed under a name, in the order they were handed, and note the name as read."""
        self._read.add(name)
        return [value for value, _module in self._values.get(name, [])]

    def get_with_modules(self, name: str) -> List[Tuple[Any, str]]:
        """Read every value handed under a name with the module that handed it, in the order they were handed, and note the name as read."""
        self._read.add(name)
        return list(self._values.get(name, []))

    def handed_by(self, name: str) -> List[str]:
        """List the modules that handed a value under a name, once each, in the order they first handed."""
        return list(dict.fromkeys(module for _value, module in self._values.get(name, [])))

    def unread_names(self) -> List[str]:
        """List each handed name that no connector read, in the order the names were first handed. A name handed only as an offer is left out."""
        return [name for name in self._values if name in self._expected and name not in self._read]


class ModuleHandoffs:
    """The handoffs as one module's connectors see them: what they hand is handed by their module."""

    def __init__(self, handoffs: Handoffs, module: str) -> None:
        self._handoffs = handoffs
        self._module = module

    def hand(self, name: str, value: Any, offer: bool = False) -> None:
        """Hand a value under a name. An offer is a value for a reader that may be absent, so it is no problem when no connector reads it."""
        self._handoffs.hand(name, value, self._module, offer)

    def get(self, name: str) -> List[Any]:
        """Read every value handed under a name, in the order they were handed."""
        return self._handoffs.get(name)

    def get_with_modules(self, name: str) -> List[Tuple[Any, str]]:
        """Read every value handed under a name with the module that handed it, in the order they were handed."""
        return self._handoffs.get_with_modules(name)


class Amender:
    """Passes a declared part through the amendments that modules loading after the declaring module list for it."""

    def __init__(self, amendments: Sequence[Tuple[str, Callable, str]], load_order: Sequence[str], issues: Issues) -> None:
        self._amendments = list(amendments)
        self._issues = issues
        self._position = {module: index for index, module in enumerate(load_order)}
        self._declared: set = set()
        self._refused: set = set()
        self._checks: Dict[str, AmendCheck] = {}

    def declare(self, name: str, check: Optional[AmendCheck] = None) -> None:
        """Declare a part, so that its amendments are not reported as naming no part. A check gives the problem with an amended value."""
        self._declared.add(name)
        if check is not None:
            self._checks[name] = check

    def amend(self, name: str, value: Any, declaring_module: str) -> Any:
        """Declare a part, pass its value through each function that a later module lists for it, in load order, and give the result. Each function receives a copy, and a result that fails the part's check is not kept."""
        self._declared.add(name)
        for listed, function, module in self._amendments:
            if listed != name:
                continue
            if self._position.get(module, -1) <= self._position.get(declaring_module, -1):
                self._refuse(name, module, declaring_module)
                continue
            value = self._apply(name, value, function, module)
        return value

    def report_undeclared(self) -> None:
        """Report each amendment whose part no connector declared."""
        for listed, _function, module in self._amendments:
            if listed not in self._declared:
                self._issues.add(f"module {module}", f"the amendment of {listed} names a part that no connector declares")

    def _apply(self, name: str, value: Any, function: Callable, module: str) -> Any:
        """Apply one amendment to a copy of the value, keeping the value as it was when the amendment fails or its result fails the check."""
        try:
            amended = function(copy.deepcopy(value))
        except Exception as error:  # an amendment is a module's code, and any failure is reported
            self._issues.add(f"module {module}", f"the amendment of {name} failed: {type(error).__name__}: {error}")
            return value
        problem = self._checks[name](amended) if name in self._checks else ""
        if problem:
            self._issues.add(f"module {module}", f"the amendment of {name} gave a value of the wrong shape, so the value before it goes on: {problem}")
            return value
        return amended

    def _refuse(self, name: str, module: str, declaring_module: str) -> None:
        """Report once an amendment from a module that does not load after the declaring module."""
        if (name, module, declaring_module) in self._refused:
            return
        self._refused.add((name, module, declaring_module))
        self._issues.add(
            f"module {module}",
            f"the amendment of {name} is not applied: module {declaring_module} declares the part, and only a module that loads after it may amend it",
        )


class ModuleAmender:
    """The amender as one module's connectors see it: the parts they amend are declared by their module."""

    def __init__(self, amender: Amender, module: str) -> None:
        self._amender = amender
        self._module = module

    def declare(self, name: str, check: Optional[AmendCheck] = None) -> None:
        """Declare a part, with an optional check of an amended value."""
        self._amender.declare(name, check)

    def amend(self, name: str, value: Any) -> Any:
        """Pass a part's value through the amendments of the modules that load after this one, and give the result."""
        return self._amender.amend(name, value, self._module)


@dataclass(frozen=True)
class SessionFacts:
    """What the baseline knows of one wiring, the same for every connector and content step: the wired folder as an absolute path, the routed content before the content steps, which notes the content-types read, and each loaded module's resolved settings by entry name, read-only."""

    places: Places
    wired_folder: str
    profile: ProfileFacts
    project_profile: Optional[ProfileFacts]
    modules: Tuple[ModuleFacts, ...]
    brand: str
    platform: str
    envs: SessionEnvs
    issues: Issues
    handoffs: Handoffs
    amender: Amender
    content: NotedContent = field(default_factory=lambda: NotedContent({}))
    module_settings: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))

    def settings_of(self, module: str) -> Optional[dict]:
        """Give a plain copy of the resolved settings of a loaded module by its entry's name, or None when no such module loads."""
        if module not in self.module_settings:
            return None
        return _thawed(self.module_settings[module])


@dataclass(frozen=True)
class SessionContext:
    """What one connector sees in one phase. The routed content, before the content steps, is there in every phase, and reading a content-type's entries notes it as read. The contributions are there only in the write phase, and the measured loads only in the last phase; otherwise each is None."""

    phase: str
    module: str
    connector: str
    places: Places
    profile: ProfileFacts
    project_profile: Optional[ProfileFacts]
    modules: Tuple[ModuleFacts, ...]
    brand: str
    platform: str
    options: dict
    envs: SessionEnvs
    writer: ConnectorWriter
    issues: Issues
    handoffs: ModuleHandoffs
    amender: ModuleAmender
    content: RoutedContent
    contributions: Any = None
    measured_loads: Optional[Tuple[MeasuredLoad, ...]] = None


# HELPERS ---------------------------------------------------------------- #


def _frozen(value: Any) -> Any:
    """Give a read-only copy of a value of settings: each object a read-only mapping and each list a tuple, at any depth."""
    if isinstance(value, Mapping):
        return MappingProxyType({key: _frozen(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_frozen(item) for item in value)
    return value


def _thawed(value: Any) -> Any:
    """Give a plain copy of a read-only value of settings: each mapping a dict and each tuple a list, at any depth."""
    if isinstance(value, Mapping):
        return {key: _thawed(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thawed(item) for item in value]
    return value


# CORE - SESSION CONTEXT ---------------------------------------------------------------- #


def session_envs_of(envs: ResolvedEnvs) -> SessionEnvs:
    """Give the envs of a resolved profile without the values of its secret ones."""
    return SessionEnvs(envs.values, envs.secrets)


def build_session_facts(
    resolved: ResolvedProfile,
    places: Places,
    wired_folder: str,
    brand: str,
    platform: str,
    amendments: Sequence[Tuple[str, Callable, str]],
    content: Mapping[str, Sequence[Entry]],
    issues: Issues,
) -> SessionFacts:
    """Gather the facts of one wiring from its resolved profile and wired folder, with fresh handoffs, an amender over the stated amendments as (part, function, entry name), a read-only copy of each loaded module's resolved settings by entry name, and a copy of the routed content, so that no connector changes what the baseline collects."""
    project = resolved.project_profile
    return SessionFacts(
        places=places,
        wired_folder=str(wired_folder),
        profile=ProfileFacts(resolved.profile.name, resolved.profile.folder),
        project_profile=ProfileFacts(project.name, project.folder) if project is not None else None,
        modules=tuple(ModuleFacts(module.name, module.folder) for module in resolved.modules),
        brand=brand,
        platform=platform,
        envs=session_envs_of(resolved.envs),
        issues=issues,
        handoffs=Handoffs(),
        amender=Amender(amendments, [module.name for module in resolved.modules], issues),
        content=NotedContent({name: tuple(copy.deepcopy(list(entries))) for name, entries in content.items()}),
        module_settings=MappingProxyType({module.name: _frozen(module.settings) for module in resolved.modules}),
    )


def context_for(
    facts: SessionFacts,
    module: LoadedModule,
    connector: str,
    phase: str,
    writer: Writer,
    contributions: Any = None,
) -> SessionContext:
    """Give the context of one connector of a module in a phase: its writer and handoffs bound to its module, a copy of its module's options, the routed content, the contributions in the write phase, and the writer's measured loads in the last phase."""
    return SessionContext(
        phase=phase,
        module=module.name,
        connector=connector,
        places=facts.places,
        profile=facts.profile,
        project_profile=facts.project_profile,
        modules=facts.modules,
        brand=facts.brand,
        platform=facts.platform,
        options=copy.deepcopy(module.settings),
        envs=facts.envs,
        writer=writer.for_connector(module.name, connector),
        issues=facts.issues,
        handoffs=ModuleHandoffs(facts.handoffs, module.name),
        amender=ModuleAmender(facts.amender, module.name),
        content=facts.content,
        contributions=contributions if phase == PHASE_WRITE else None,
        measured_loads=tuple(writer.measured_loads()) if phase == PHASE_LAST else None,
    )
