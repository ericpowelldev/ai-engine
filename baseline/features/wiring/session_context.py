"""The context a connector receives: the facts the baseline knows of the session with the routed content, the connector's own writer and options, the handoffs between modules, and the amender."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

from baseline.features.wiring.wiring_load import PHASE_MEASURE, PHASE_WRITE
from baseline.features.content.collect import SessionTexts
from baseline.features.content.entry import Entry
from baseline.features.issues.issues import Issues
from baseline.features.profiles.envs import value_or_environment
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.features.wired_folder.places import Places
from baseline.features.wired_folder.writer import ConnectorWriter, MeasuredLoad, Writer
from lib.documents.value_text import value_text

# TYPES ---------------------------------------------------------------- #

# A check of an amended value: it gives the problem with the value, or an empty text.
AmendCheck = Callable[[Any], str]

# The routed content as connectors see it: the entries of each content-type, in load order.
RoutedContent = Mapping[str, Tuple[Entry, ...]]


@dataclass(frozen=True)
class ProfileFacts:
    """A profile as a connector sees it: its name and its folder."""

    name: str
    folder: str


@dataclass(frozen=True)
class ModuleFacts:
    """A loaded module as a connector sees it: its module key, its folder, its label (the name of its module.json, or None), its features, each with whether it is on, in the order the module lists them, and the path of each script that its module.json names."""

    key: str
    folder: str
    label: Optional[str] = None
    features: Mapping[str, bool] = field(default_factory=dict)
    scripts: Mapping[str, str] = field(default_factory=dict)


class SessionEnvs:
    """The envs of a session as text, without the values of the secret ones, with a way to tell that a name is secret, and that no loaded module lists it. `listed_names` is None where the listing is not judged, and `environ` is the real environment, which gives a value to a name that no file states."""

    def __init__(self, values: Mapping[str, str], secret_names: FrozenSet[str], listed_names: Optional[FrozenSet[str]] = None, environ: Optional[Mapping[str, str]] = None) -> None:
        self.values: Mapping[str, str] = MappingProxyType({name: value for name, value in values.items() if name not in secret_names})
        self._secret_names = frozenset(secret_names)
        self._listed_names = listed_names
        self._environ = environ or {}

    def is_secret(self, name: str) -> bool:
        """Tell whether an env is a secret, whose value no connector receives."""
        return name in self._secret_names

    def is_listed(self, name: str) -> bool:
        """Tell whether a loaded module lists an env in its `module.json`, which every env passes where the listing is not judged."""
        return self._listed_names is None or name in self._listed_names

    def text_of(self, name: str) -> Optional[str]:
        """Give the value of an env as text, an empty text when it is empty, or None when it is not set or is a secret."""
        if self.is_secret(name):
            return None
        return value_or_environment(self.values, self._environ, name)


class Handoffs:
    """Values that connectors hand to other connectors by name, each with the module that handed it."""

    def __init__(self) -> None:
        self._values: Dict[str, List[Tuple[Any, str]]] = {}

    def hand(self, name: str, value: Any, module: str) -> None:
        """Hand a value under a name for the module that hands it."""
        self._values.setdefault(name, []).append((value, module))

    def get(self, name: str) -> List[Any]:
        """Read every value handed under a name, in the order they were handed."""
        return [value for value, _module in self._values.get(name, [])]

    def get_with_modules(self, name: str) -> List[Tuple[Any, str]]:
        """Read every value handed under a name with the module that handed it, in the order they were handed."""
        return list(self._values.get(name, []))


class ModuleHandoffs:
    """The handoffs as one module's connectors see them: what they hand is handed by their module."""

    def __init__(self, handoffs: Handoffs, module: str) -> None:
        self._handoffs = handoffs
        self._module = module

    def hand(self, name: str, value: Any) -> None:
        """Hand a value under a name."""
        self._handoffs.hand(name, value, self._module)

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
        self._checks: Dict[str, AmendCheck] = {}

    def declare(self, name: str, check: AmendCheck) -> None:
        """Give a part a check of its amended values: the check gives the problem with a value, or an empty text."""
        self._checks[name] = check

    def amend(self, name: str, value: Any, declaring_module: str) -> Any:
        """Pass a part's value through each function that a later module lists for it, in load order, and give the result. Each function receives a copy, and a result that fails the part's check is not kept. An amendment from a module that does not load after the declaring module is passed over silently."""
        for listed, function, module in self._amendments:
            if listed != name:
                continue
            if self._position.get(module, -1) <= self._position.get(declaring_module, -1):
                continue
            value = self._apply(name, value, function, module)
        return value

    def _apply(self, name: str, value: Any, function: Callable, module: str) -> Any:
        """Apply one amendment to a copy of the value, keeping the value as it was when the amendment fails or its result fails the check."""
        try:
            amended = function(copy.deepcopy(value))
        except (Exception, SystemExit) as error:  # an amendment is a module's code, and any failure is reported
            self._issues.add(self._issues.module_source(module), f"the amendment of {name} failed: {type(error).__name__}: {error}")
            return value
        problem = self._checks[name](amended) if name in self._checks else ""
        if problem:
            self._issues.add(self._issues.module_source(module), f"the amendment of {name} gave a value of the wrong shape, so the value before it goes on: {problem}")
            return value
        return amended


class ModuleAmender:
    """The amender as one module's connectors see it: the parts they amend are declared by their module."""

    def __init__(self, amender: Amender, module: str) -> None:
        self._amender = amender
        self._module = module

    def declare(self, name: str, check: AmendCheck) -> None:
        """Give a part a check of its amended values."""
        self._amender.declare(name, check)

    def amend(self, name: str, value: Any) -> Any:
        """Pass a part's value through the amendments of the modules that load after this one, and give the result."""
        return self._amender.amend(name, value, self._module)


@dataclass(frozen=True)
class SessionFacts:
    """What the baseline knows of one wiring, the same for every connector and content step: the wired folder as an absolute path and the routed content before the content steps, read-only. `limits` are the resolved limits by group, and `limit_defaults` those of the engine's own profile, both read-only at every depth. It holds no other setting of a module: a connector reads its own in its context's options."""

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
    content: RoutedContent = field(default_factory=lambda: MappingProxyType({}))
    limits: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    limit_defaults: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True)
class SessionContext:
    """What one connector sees in one phase, with its module's key and its module's folder. The routed content, before the content steps, is there in every phase. The texts of the session are there only in the write phase, and the measured loads only in the measure phase; otherwise each is None. `limits` are the resolved limits by group, and `limit_defaults` those of the engine's own profile, both read-only at every depth."""

    phase: str
    module_key: str
    module_folder: str
    connector: str
    places: Places
    profile: ProfileFacts
    project_profile: Optional[ProfileFacts]
    modules: Tuple[ModuleFacts, ...]
    brand: str
    platform: str
    options: dict
    option_defaults: dict
    limits: Mapping[str, Any]
    limit_defaults: Mapping[str, Any]
    envs: SessionEnvs
    writer: ConnectorWriter
    issues: Issues
    handoffs: ModuleHandoffs
    amender: ModuleAmender
    content: RoutedContent
    texts: Optional[SessionTexts] = None
    measured_loads: Optional[Tuple[MeasuredLoad, ...]] = None


# CORE - SESSION CONTEXT ---------------------------------------------------------------- #


def session_envs_of(resolved: ResolvedProfile) -> SessionEnvs:
    """Give the envs of a resolved profile as text, without the values of its secret ones."""
    envs = resolved.envs
    listed = frozenset(name for module in resolved.modules for name in module.declaration.envs)
    return SessionEnvs({name: value_text(value) for name, value in envs.values.items()}, envs.secrets, listed, envs.environ)


def _read_only(value: Any) -> Any:
    """Give a value whose objects and lists cannot be changed, at any depth: a list becomes a tuple."""
    if isinstance(value, dict):
        return MappingProxyType({key: _read_only(item) for key, item in value.items()})
    return tuple(_read_only(item) for item in value) if isinstance(value, list) else value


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
    """Gather the facts of one wiring from its resolved profile and wired folder, with fresh handoffs, an amender over the stated amendments as (part, function, module key), and a copy of the routed content, so that no connector changes what the baseline collects."""
    project = resolved.project_profile
    return SessionFacts(
        places=places,
        wired_folder=str(wired_folder),
        profile=ProfileFacts(resolved.profile.name, resolved.profile.folder),
        project_profile=ProfileFacts(project.name, project.folder) if project is not None else None,
        modules=tuple(ModuleFacts(module.key, module.folder, module.label, MappingProxyType(module.features), MappingProxyType(module.declaration.scripts)) for module in resolved.modules),
        brand=brand,
        platform=platform,
        envs=session_envs_of(resolved),
        issues=issues,
        handoffs=Handoffs(),
        amender=Amender(amendments, [module.key for module in resolved.modules], issues),
        content=MappingProxyType({name: tuple(copy.deepcopy(list(entries))) for name, entries in content.items()}),
        limits=_read_only(resolved.limits),
        limit_defaults=_read_only(resolved.limit_defaults),
    )


def context_for(
    facts: SessionFacts,
    module: LoadedModule,
    connector: str,
    phase: str,
    writer: Writer,
    texts: Optional[SessionTexts] = None,
) -> SessionContext:
    """Give the context of one connector of a module in a phase: its writer and handoffs bound to its module, a copy of its module's options, the routed content, the texts of the session in the write phase, and the writer's measured loads in the last phase."""
    return SessionContext(
        phase=phase,
        module_key=module.key,
        module_folder=module.folder,
        connector=connector,
        places=facts.places,
        profile=facts.profile,
        project_profile=facts.project_profile,
        modules=facts.modules,
        brand=facts.brand,
        platform=facts.platform,
        options=copy.deepcopy(module.settings),
        option_defaults=module.declaration.default_settings,
        limits=facts.limits,
        limit_defaults=facts.limit_defaults,
        envs=facts.envs,
        writer=writer.for_connector(module.key, connector),
        issues=facts.issues,
        handoffs=ModuleHandoffs(facts.handoffs, module.key),
        amender=ModuleAmender(facts.amender, module.key),
        content=facts.content,
        texts=texts if phase == PHASE_WRITE else None,
        measured_loads=tuple(writer.measured_loads()) if phase == PHASE_MEASURE else None,
    )
