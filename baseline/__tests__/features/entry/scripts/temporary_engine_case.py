"""The test case of the engine's scripts: a temporary engine root of links to the real engine with a fixture module that hands launch facts, a temporary home, and a temporary folder of programs as the whole path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib.util
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Optional
from unittest import mock

from baseline.__tests__.engine_test_helpers import link_engine_parts, write_json, write_stock_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    TEMPLATES_FOLDER_NAME,
)
from baseline.features.launching.machine import MAC, Machine
from baseline.features.wired_folder.location import wired_folder_of
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
BRAND_WITHOUT_FACTS = "brandy"
FIXTURE_MODULE = Path(__file__).resolve().parents[4] / "__fixtures__" / "features" / "entry" / "scripts" / "launch" / "agent-brandx"
LINKED_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, TEMPLATES_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME)

# HELPERS ---------------------------------------------------------------- #


def fixture_launch_facts() -> dict:
    """Read the launch facts that the fixture module hands from its own connectors file."""
    spec = importlib.util.spec_from_file_location("fixture_launch_connectors", FIXTURE_MODULE / "features" / "agent" / "wiring" / BRAND / "connectors.py")
    connectors = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(connectors)
    return dict(connectors.LAUNCH_FACTS)


def make_engine(folder: Path) -> Path:
    """Make a temporary engine root in a folder: links to the real code, the fixture module, and an engine's own profile that loads it."""
    engine = link_engine_parts(folder, LINKED_PARTS)
    shutil.copytree(FIXTURE_MODULE, engine / MODULES_FOLDER_NAME / FIXTURE_MODULE.name, ignore=shutil.ignore_patterns("__pycache__"))
    write_stock_profile(engine, [f"../../{MODULES_FOLDER_NAME}/{FIXTURE_MODULE.name}"])
    return engine


def write_facts(engine: Path, facts: dict) -> None:
    """Make the fixture brand's module of an engine hand these launch facts."""
    file = engine / MODULES_FOLDER_NAME / FIXTURE_MODULE.name / "features" / "agent" / "wiring" / BRAND / "connectors.py"
    file.write_text(f"HAND = [lambda context: context.handoffs.hand('launch_facts', {facts!r})]\n", encoding="utf-8")


# HELPERS - SHARED VALUES ---------------------------------------------------------------- #

FIXTURE_FACTS = fixture_launch_facts()

# CORE - TEST CASE ---------------------------------------------------------------- #


class TemporaryEngineTestCase(unittest.TestCase):
    """Each test has a temporary engine root (links to the real code, its own engine's profile and `.local/`), a temporary home that `HOME` names too, and a temporary folder of programs as the whole of `PATH`."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(os.path.abspath(temporary.name))
        self.home = self.base / "home"
        self.programs = self.base / "programs"
        for folder in (self.home, self.programs):
            folder.mkdir()
        self.engine = make_engine(self.base / "engine")
        patcher = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def machine(self) -> Machine:
        """Describe the temporary machine."""
        return Machine(MAC, self.home)

    def make_profile(self, folder: Path, data: dict) -> Path:
        """Write a profile file into a folder."""
        write_json(folder / PROFILE_FILE_NAME, data)
        return folder

    def wired_folder(self, profile: Path, brand: str = BRAND, project_profile: Optional[Path] = None) -> Path:
        """Give a wired folder of a profile for a brand: its own, or the one of a project's profile laid over it."""
        return wired_folder_of(profile, brand, str(project_profile) if project_profile is not None else None)
