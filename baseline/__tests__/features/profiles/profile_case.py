"""The test case of the tests that resolve a profile: a temporary engine whose own profile loads three modules, and a launched profile over it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from typing import Any, List, Mapping, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.issues.issues import Issues
from baseline.features.modules.engine_version import parse_version
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.profiles.resolve import ResolvedProfile, resolve_profile

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_VERSION = parse_version("3.1.0")

# CORE - PROFILE TEST CASE ---------------------------------------------------------------- #


class ProfileTestCase(unittest.TestCase):
    """The engine's own profile names the baseline and loads `alpha`, `beta`, which is off, and `gamma`, and the launched profile states nothing yet."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = os.path.realpath(temporary.name)
        self.engine = os.path.join(self.root, "engine")
        self.home = os.path.join(self.root, "home")
        self.issues = Issues()
        write_json(os.path.join(self.engine, "version.json"), {"version": str(ENGINE_VERSION)})
        self.baseline = self.module("engine/baseline", options={"tone": "plain"}, features={"till": True})
        self.module("engine/modules/alpha", options={"size": 1, "tags": ["a"], "loud": False}, features={"bell": True, "horn": False})
        self.module("engine/modules/beta")
        self.module("engine/modules/gamma")
        names = {"baseline": f"{ENGINE_PATH_PREFIX}baseline", **{name: f"{ENGINE_PATH_PREFIX}modules/{name}" for name in ("alpha", "beta", "gamma")}}
        self.stock = self.profile("engine/profiles/stock", modules=names, load_order=["alpha", "beta", "gamma"], configuration={"beta": {"enabled": False}})
        self.launched = self.profile("profiles/bakery")

    def module(self, relative: str, **parts: Any) -> str:
        """Make a module folder with a `module.json` and give its path."""
        folder = os.path.normpath(os.path.join(self.root, relative))
        write_json(os.path.join(folder, "module.json"), {"name": os.path.basename(folder), **parts})
        return folder

    def profile(self, relative: str, **parts: Any) -> str:
        """Write the `profile.json` of a folder and give the folder."""
        folder = os.path.normpath(os.path.join(self.root, relative))
        write_json(os.path.join(folder, "profile.json"), parts)
        return folder

    def launch(self, **parts: Any) -> None:
        """Write the parts of the launched profile."""
        self.profile("profiles/bakery", **parts)

    def env(self, folder: str, envs: Optional[dict] = None, secrets: Optional[dict] = None) -> str:
        """Write a profile's `.local/env.json` and give its path."""
        file = os.path.join(folder, ".local", "env.json")
        write_json(file, {"envs": envs or {}, "secrets": secrets or {}})
        return file

    def resolve(self, project: Optional[str] = None, environ: Optional[Mapping[str, str]] = None) -> ResolvedProfile:
        """Resolve the launched profile with fresh issues, checking that the baseline comes first."""
        self.issues = Issues()
        resolved = resolve_profile(self.launched, project, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ=environ or {})
        self.assertEqual((resolved.entries[0].path, resolved.modules[0].folder), (self.baseline, self.baseline))
        return resolved

    def order(self, resolved: ResolvedProfile) -> List[str]:
        """List the folder names of the load order, without the baseline."""
        return [os.path.basename(entry.path) for entry in resolved.entries[1:]]

    def loaded(self, resolved: ResolvedProfile, name: str) -> LoadedModule:
        """Give the loaded module of a folder name."""
        return next(module for module in resolved.modules if os.path.basename(module.folder) == name)

    def assert_issues(self, *parts: str) -> None:
        """Check that the last resolving gave one issue per text given, in any order, and that each text is in one."""
        found = [issue.message for issue in self.issues]
        self.assertEqual(len(found), len(parts), found)
        for part in parts:
            self.assertTrue(any(part in message for message in found), (part, found))
