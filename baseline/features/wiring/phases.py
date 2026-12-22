"""The five phases of a wiring: hand, read, write, last, and measure, each running the connectors of every loaded module in load order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, Optional, Sequence

from baseline.features.content.collect import SessionTexts
from baseline.features.wiring.session_context import SessionFacts, context_for
from baseline.features.wiring.wiring_load import PHASES, Connector, ModuleWiring
from baseline.features.issues.issues import Issues
from baseline.features.profiles.resolve import LoadedModule
from baseline.features.wired_folder.writer import Writer

# HELPERS ---------------------------------------------------------------- #


def _connector_source(issues: Issues, module: str, connector: Connector) -> str:
    """Name a connector in an issue by its module and its name."""
    return f"{issues.module_source(module)}, connector {connector.name}"


# CORE - PHASE RUNNER ---------------------------------------------------------------- #


class PhaseRunner:
    """Runs the phases of one wiring over the loaded modules' wirings, in load order, and for each module in the order of its features, each feature's `wiring/shared/` connectors before its brand's."""

    def __init__(self, wirings: Sequence[ModuleWiring], modules: Sequence[LoadedModule], facts: SessionFacts, writer: Writer) -> None:
        self._wirings = list(wirings)
        self._modules: Dict[str, LoadedModule] = {module.key: module for module in modules}
        self._facts = facts
        self._writer = writer

    def run(self, phase: str, texts: Optional[SessionTexts] = None) -> None:
        """Run one phase's connectors of every module in load order. The texts of the session reach the connectors in the write phase only."""
        if phase not in PHASES:
            raise ValueError(f"{phase!r} is not a phase of a wiring")
        for wiring in self._wirings:
            module = self._modules.get(wiring.key)
            if module is None:
                continue
            for connector in wiring.connectors.get(phase, []):
                self._call(phase, module, connector, texts)

    def finish(self) -> None:
        """Keep the files of the wirings that failed to load. It comes before the writer finishes."""
        self._keep_files_of_failed_wiring()

    def _call(self, phase: str, module: LoadedModule, connector: Connector, texts: Optional[SessionTexts]) -> None:
        """Call one connector with its context. An exception is a wiring issue, the connector's files of the last run are kept, and the run goes on."""
        context = context_for(self._facts, module, connector.name, phase, self._writer, texts)
        try:
            connector.function(context)
        except (Exception, SystemExit) as error:  # a connector is a module's code, and any failure is reported
            self._writer.carry_forward(module.key, connector.name)
            self._facts.issues.add(_connector_source(self._facts.issues, module.key, connector), f"failed in the {phase} phase: {type(error).__name__}: {error}")

    def _keep_files_of_failed_wiring(self) -> None:
        """Keep the files of the last run of each module whose connectors file failed to load, except those that this run wrote again."""
        for wiring in self._wirings:
            if wiring.failed_files:
                self._writer.carry_forward(wiring.key)
