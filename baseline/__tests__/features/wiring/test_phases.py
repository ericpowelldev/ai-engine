"""Tests of the five phases of a wiring: the order of the connectors, a failing connector, amendments by load order, what each phase sees, and the warnings for handed forms that nothing reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Dict, List, Sequence, Tuple

from baseline.features.wiring.phases import PhaseRunner
from baseline.features.wiring.session_context import Amender, Handoffs, ProfileFacts, SessionEnvs, SessionFacts
from baseline.features.wiring.wiring_load import PHASE_HAND, PHASE_LAST, PHASE_MEASURE, PHASE_READ, PHASE_WRITE, PHASES, SHARED_FOLDER_NAME, Connector, ModuleWiring
from baseline.features.issues.issues import Issues, module_text
from baseline.features.launching.launch_facts import LAUNCH_FACTS_HANDOFF
from baseline.features.modules.declaration import ModuleDeclaration
from baseline.features.profiles.load_order import LoadOrderEntry
from baseline.features.profiles.resolve import LoadedModule
from baseline.features.wired_folder.places import places_of
from baseline.features.wired_folder.writer import PART_BODY, Load, Writer
from baseline.file_names import AI_FOLDER_NAME

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PLATFORM = "a-platform"
LABEL = "The first oven"

# HELPERS ---------------------------------------------------------------- #

# Connectors of one module as (folder, phase, function), in the order the module states them.
StatedConnectors = Sequence[Tuple[str, str, Callable]]


def loaded_module(name: str, folder: str) -> LoadedModule:
    """Build a loaded module with no options."""
    return LoadedModule(name, folder, ModuleDeclaration(Path(folder), name), LoadOrderEntry(folder))


def module_wiring(name: str, folder: str, stated: StatedConnectors, failed_files: Sequence[str] = ()) -> ModuleWiring:
    """Build a module's wiring from its connectors."""
    wiring = ModuleWiring(name, folder, {phase: [] for phase in PHASES}, failed_files=list(failed_files))
    for _folder, phase, function in stated:
        wiring.connectors[phase].append(Connector(function.__name__, function))
    return wiring


# CORE - PHASES TESTS ---------------------------------------------------------------- #


class PhasesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.wired_folder = Path(self.root, "profile", ".local", AI_FOLDER_NAME, BRAND, "profile")

    def runner(self, wirings: Dict[str, StatedConnectors], amendments: Sequence[tuple] = (), failed: Sequence[str] = ()) -> Tuple[PhaseRunner, SessionFacts, Writer]:
        """Build a runner over modules named in load order, with a fresh writer of the wired folder."""
        issues = Issues()
        names = list(wirings)
        facts = SessionFacts(
            places=places_of(Path(self.root, "profile"), Path(self.root, "engine"), {}),
            wired_folder=str(self.wired_folder),
            profile=ProfileFacts("profile", os.path.join(self.root, "profile")),
            project_profile=None,
            modules=(),
            brand=BRAND,
            platform=PLATFORM,
            envs=SessionEnvs({}, frozenset()),
            issues=issues,
            handoffs=Handoffs(),
            amender=Amender(amendments, names, issues),
        )
        folders = {name: os.path.join(self.root, "modules", name) for name in names}
        modules = [loaded_module(name, folders[name]) for name in names]
        built = [module_wiring(name, folders[name], stated, ["connectors.py"] if name in failed else []) for name, stated in wirings.items()]
        writer = Writer(self.wired_folder, brand=BRAND, profile="profile")
        return PhaseRunner(built, modules, facts, writer), facts, writer

    def run_all(self, runner: PhaseRunner, texts: object = None) -> None:
        """Run the five phases in order, then finish them."""
        for phase in PHASES:
            runner.run(phase, texts)
        runner.finish()

    def test_each_phase_runs_over_every_module_in_load_order_with_shared_connectors_first(self) -> None:
        calls: List[Tuple[str, str, str]] = []

        def recorder(name: str) -> Callable:
            """Give a connector that records its calls under a name."""
            def connector(context) -> None:
                """Record the phase, the module, and the name."""
                calls.append((context.phase, context.module_key, name))

            connector.__name__ = name
            return connector

        stated = {
            "first": [(BRAND, PHASE_HAND, recorder("first-brand")), (SHARED_FOLDER_NAME, PHASE_HAND, recorder("first-shared")), (BRAND, PHASE_LAST, recorder("first-last"))],
            "second": [(SHARED_FOLDER_NAME, PHASE_HAND, recorder("second-shared")), (BRAND, PHASE_WRITE, recorder("second-write"))],
        }
        runner, _facts, _writer = self.runner(stated)
        self.run_all(runner)
        self.assertEqual(
            calls,
            [
                (PHASE_HAND, "first", "first-brand"),
                (PHASE_HAND, "first", "first-shared"),
                (PHASE_HAND, "second", "second-shared"),
                (PHASE_WRITE, "second", "second-write"),
                (PHASE_LAST, "first", "first-last"),
            ],
        )

    def test_a_failing_connector_is_an_issue_that_names_it_and_the_run_goes_on(self) -> None:
        ran: List[str] = []

        def breaks(context) -> None:
            """Raise, as a connector that fails."""
            raise RuntimeError("no oven")

        def goes_on(context) -> None:
            """Record that the module's connector ran."""
            ran.append(context.module_key)

        runner, facts, _writer = self.runner({"first": [(BRAND, PHASE_READ, breaks)], "second": [(BRAND, PHASE_READ, goes_on)]})
        self.run_all(runner)
        self.assertEqual(ran, ["second"])
        self.assertEqual([(issue.source, "no oven" in issue.message) for issue in facts.issues], [("module first, connector breaks", True)])

    def test_a_failing_connector_names_its_module_by_folder_and_label_once_the_modules_are_named(self) -> None:
        def breaks(context) -> None:
            """Raise, as a connector that fails."""
            raise RuntimeError("no oven")

        runner, facts, _writer = self.runner({"first": [(BRAND, PHASE_READ, breaks)]})
        folder = os.path.join(self.root, "modules", "first")
        facts.issues.name_modules([SimpleNamespace(key="first", folder=folder, label=LABEL)])
        self.run_all(runner)
        self.assertEqual([issue.source for issue in facts.issues], [f"module {module_text(folder, LABEL)}, connector breaks"])

    def test_the_files_of_a_failing_connector_and_of_a_wiring_that_failed_to_load_are_kept(self) -> None:
        def writes(context) -> None:
            """Write one file named for the module."""
            context.writer.write(f"{context.module_key}.txt", "text\n")

        def breaks(context) -> None:
            """Raise, as a connector that fails."""
            raise RuntimeError("no oven")

        breaks.__name__ = "writes"
        first, _facts, writer = self.runner({"first": [(BRAND, PHASE_WRITE, writes)], "second": [(BRAND, PHASE_WRITE, writes)]})
        self.run_all(first)
        writer.finish()
        again, _facts, writer = self.runner({"first": [(BRAND, PHASE_WRITE, breaks)], "second": []}, failed=["second"])
        self.run_all(again)
        self.assertEqual(writer.finish(), [])
        self.assertEqual(sorted(path.name for path in self.wired_folder.iterdir() if path.suffix == ".txt"), ["first.txt", "second.txt"])

    def test_an_amendment_applies_only_from_a_module_later_than_the_declaring_one(self) -> None:
        results: List[str] = []

        def declares(context) -> None:
            """Amend a value and record the result."""
            results.append(context.amender.amend("greeting", "hello"))

        amendments = [("greeting", lambda value: value + " from before", "first"), ("greeting", lambda value: value + " from after", "third")]
        runner, facts, _writer = self.runner({"first": [], "second": [(BRAND, PHASE_READ, declares)], "third": []}, amendments)
        self.run_all(runner)
        self.assertEqual(results, ["hello from after"])
        self.assertEqual(list(facts.issues), [])

    def test_the_texts_reach_only_the_write_phase_and_the_measured_loads_only_the_measure_phase(self) -> None:
        seen: Dict[str, tuple] = {}

        def looks(context) -> None:
            """Write a file in the last phase and record what each phase sees."""
            if context.phase == PHASE_LAST:
                context.writer.write("piece.md", "a body\n", Load("notes", PART_BODY))
            seen[context.phase] = (context.texts, context.measured_loads)

        texts = object()
        runner, _facts, _writer = self.runner({"first": [(BRAND, phase, looks) for phase in PHASES]})
        self.run_all(runner, texts)
        self.assertEqual({phase: seen[phase][0] is texts for phase in PHASES}, {PHASE_HAND: False, PHASE_READ: False, PHASE_WRITE: True, PHASE_LAST: False, PHASE_MEASURE: False})
        self.assertIsNone(seen[PHASE_LAST][1])
        self.assertEqual([(load.path, load.module, load.content_type) for load in seen[PHASE_MEASURE][1]], [("piece.md", "first", "notes")])

    def test_a_handed_form_that_nothing_reads_gives_no_issue(self) -> None:
        def hands(context) -> None:
            """Hand values under names."""
            context.handoffs.hand("parts", {"text": context.module_key})
            context.handoffs.hand("seen", 1)
            context.handoffs.hand(LAUNCH_FACTS_HANDOFF, {})

        def reads(context) -> None:
            """Read a handed value."""
            context.handoffs.get("seen")

        runner, facts, _writer = self.runner({"first": [(BRAND, PHASE_HAND, hands)], "second": [(BRAND, PHASE_HAND, hands), (BRAND, PHASE_READ, reads)]})
        self.run_all(runner)
        self.assertEqual(list(facts.issues), [])

    def test_an_unknown_phase_is_refused(self) -> None:
        runner, _facts, _writer = self.runner({"first": []})
        with self.assertRaises(ValueError):
            runner.run("no-such-phase")


if __name__ == "__main__":
    unittest.main()
