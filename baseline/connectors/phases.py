"""The four phases of a wiring: hand, read, write, and last, each running the connectors of every loaded module in load order, and the warnings once the phases are done."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Sequence

from baseline.connectors.session_context import Handoffs, SessionFacts, context_for
from baseline.connectors.wiring_load import PHASES, Connector, ModuleWiring
from baseline.issues.issues import Issues
from baseline.launching.launch_facts import LAUNCH_FACTS_HANDOFF
from baseline.profiles.resolve import LoadedModule
from baseline.wired_folder.writer import Writer

# CONSTANTS ---------------------------------------------------------------- #

# Handed forms that the baseline reads itself, so that no connector reading them is no warning.
READ_BY_BASELINE = (LAUNCH_FACTS_HANDOFF,)

# HELPERS ---------------------------------------------------------------- #


def _connector_source(module: str, connector: Connector) -> str:
    """Name a connector in an issue by its module and its name."""
    return f"module {module}, connector {connector.name}"


def report_unread_handoffs(handoffs: Handoffs, issues: Issues, read_by_baseline: Sequence[str] = READ_BY_BASELINE) -> None:
    """Warn once per handed form that no connector read, naming the modules that handed it. The forms the baseline reads are left out."""
    for name in handoffs.unread_names():
        if name in read_by_baseline:
            continue
        issues.add(f"handoff {name}", f"handed by {', '.join(handoffs.handed_by(name))}, and no loaded module reads it")


# CORE - PHASE RUNNER ---------------------------------------------------------------- #


class PhaseRunner:
    """Runs the phases of one wiring over the loaded modules' wirings, in load order, each module's `wiring/shared/` connectors before its brand's."""

    def __init__(self, wirings: Sequence[ModuleWiring], modules: Sequence[LoadedModule], facts: SessionFacts, writer: Writer) -> None:
        self._wirings = list(wirings)
        self._modules: Dict[str, LoadedModule] = {module.name: module for module in modules}
        self._facts = facts
        self._writer = writer

    def run(self, phase: str, contributions: Any = None) -> None:
        """Run one phase's connectors of every module in load order. The contributions reach the connectors in the write phase only."""
        if phase not in PHASES:
            raise ValueError(f"{phase!r} is not a phase of a wiring")
        for wiring in self._wirings:
            module = self._modules.get(wiring.name)
            if module is None:
                continue
            for connector in wiring.connectors.get(phase, []):
                self._call(phase, module, connector, contributions)

    def finish(self) -> None:
        """Keep the files of the wirings that failed to load, then report each amendment whose part no connector declared, and each handed form that nothing read. It comes before the writer finishes."""
        self._keep_files_of_failed_wiring()
        self._facts.amender.report_undeclared()
        report_unread_handoffs(self._facts.handoffs, self._facts.issues)

    def _call(self, phase: str, module: LoadedModule, connector: Connector, contributions: Any) -> None:
        """Call one connector with its context. An exception is a wiring issue, the connector's files of the last run are kept, and the run goes on."""
        context = context_for(self._facts, module, connector.name, phase, self._writer, contributions)
        try:
            connector.function(context)
        except Exception as error:  # a connector is a module's code, and any failure is reported
            self._writer.carry_forward(module.name, connector.name)
            self._facts.issues.add(_connector_source(module.name, connector), f"failed in the {phase} phase: {type(error).__name__}: {error}")

    def _keep_files_of_failed_wiring(self) -> None:
        """Keep the files of the last run of each module whose connectors file failed to load, except those that this run wrote again."""
        for wiring in self._wirings:
            if wiring.failed_files:
                self._writer.carry_forward(wiring.name)
