"""The engine, the baseline, each stock module, and each module of an example have no finding of a scripted audit that no exception covers. Each target is a test of its own, found on disk, so a new module is judged without a change here.

Run one by name: `python3 -m unittest __tests__.test_principles.PrinciplesTest.test_engine`, or choose by a part of the name with `-k`.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import platform
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, stock_brand, write_json
from baseline.features.issues.issues import Issues
from baseline.features.launching.machine import home_folder_of, machine_platform
from baseline.features.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.profiles.resolve import ResolvedProfile, resolve_profile_folder
from baseline.features.wired_folder.places import places_of
from baseline.file_names import BASELINE_FOLDER_NAME, ENV_FILE_NAME, ENVS_KEY, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PLACES_PATH, PROFILE_FILE_NAME, PROFILES_FOLDER_NAME, SECRETS_KEY
from lib.files.files import render_json_object, write_whole
from lib.forms.audit_exceptions import read_exceptions
from lib.names.names import path_key

MAINTENANCE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / "maintenance"
AUDITS_FOLDER = MAINTENANCE_FOLDER / "features" / "audits"

runner = import_module_file(AUDITS_FOLDER / "runner.py")
exceptions = import_module_file(AUDITS_FOLDER / "exceptions.py")
findings_form = import_module_file(AUDITS_FOLDER / "rules" / "findings.py")

# CONSTANTS ---------------------------------------------------------------- #

# The audits that a test does not run here: the tests of the target, and the two that judge a session's profile rather than the target.
LEFT_OUT_AUDITS = ("tests", "validity", "name_clashes")
EXAMPLES_FOLDER = ENGINE_SOURCE_ROOT / "examples"
SESSION_PROFILE_NAME = "principles"

# HELPERS ---------------------------------------------------------------- #


def module_folders_in(folder: Path) -> List[Path]:
    """List the folders of the modules directly in a folder, in name order."""
    return sorted(declaration.parent for declaration in folder.glob(f"*/{MODULE_FILE_NAME}"))


def targets() -> Dict[str, Path]:
    """Give each folder to judge by the name of its test: the engine, the baseline, each stock module, and each module of each example."""
    found = {"test_engine": ENGINE_SOURCE_ROOT, "test_baseline": ENGINE_SOURCE_ROOT / BASELINE_FOLDER_NAME}
    found.update({f"test_module_{module.name}": module for module in module_folders_in(ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME)})
    for example in sorted(path for path in EXAMPLES_FOLDER.iterdir() if path.is_dir()):
        found.update({f"test_example_{example.name}_{module.name}": module for module in module_folders_in(example / MODULES_FOLDER_NAME)})
    return {name.replace("-", "_"): folder for name, folder in found.items()}


def example_profiles_of(target: Path) -> List[Optional[Path]]:
    """Give the profiles of the example that holds a target, or for any other target only none, which stands for the stock profile."""
    if EXAMPLES_FOLDER not in target.parents:
        return [None]
    example = EXAMPLES_FOLDER / target.relative_to(EXAMPLES_FOLDER).parts[0]
    return [declaration.parent for declaration in sorted((example / PROFILES_FOLDER_NAME).glob(f"*/{PROFILE_FILE_NAME}"))] or [None]


def env_values_of(target: Path) -> Dict[str, Dict[str, str]]:
    """Give a made-up value for each env that the module of a target lists, the secrets apart, as a profile's env file states them."""
    declaration = target / MODULE_FILE_NAME
    listed = json.loads(declaration.read_text(encoding="utf-8")).get(ENVS_KEY, {}) if declaration.is_file() else {}
    values: Dict[str, Dict[str, str]] = {ENVS_KEY: {}, SECRETS_KEY: {}}
    for name, stated in listed.items():
        values[SECRETS_KEY if stated.get("secret") else ENVS_KEY][name] = "made-up"
    return values


def resolved_over(folder: Path, extended: Optional[Path], envs: Dict[str, Dict[str, str]], home_folder: str, environ: Dict[str, str]) -> Tuple[Path, ResolvedProfile]:
    """Write a temporary profile with its env file, over another profile when one is given, and give its folder and what it resolves to."""
    profile = folder / SESSION_PROFILE_NAME
    write_json(profile / PROFILE_FILE_NAME, {"name": SESSION_PROFILE_NAME, **({"extends": str(extended)} if extended else {})})
    write_json(profile / LOCAL_FOLDER_NAME / ENV_FILE_NAME, envs)
    return profile, resolve_profile_folder(str(profile), None, str(ENGINE_SOURCE_ROOT), home_folder, Issues(), environ=environ)


def session_environ(root: Path, target: Path) -> Dict[str, str]:
    """Make, under a temporary folder, a session on the real engine for a target, and give its environment. The session's profile extends the stock profile, or for a module of an example the profile of the example that loads the target with the most modules."""
    home = root / "home"
    home.mkdir()
    environ = {
        BRAND_VARIABLE: stock_brand(),
        ENGINE_ROOT_VARIABLE: str(ENGINE_SOURCE_ROOT),
        MODULE_FOLDER_VARIABLE: str(MAINTENANCE_FOLDER),
        "HOME": str(home),
        "USERPROFILE": str(home),
        "PATH": os.environ.get("PATH", ""),
    }
    home_folder = str(home_folder_of(environ, machine_platform(platform.system())))
    candidates = [resolved_over(root / str(number), extended, env_values_of(target), home_folder, environ) for number, extended in enumerate(example_profiles_of(target))]
    key = path_key(target)
    profile, resolved = max(candidates, key=lambda candidate: (any(module.key == key for module in candidate[1].modules), len(candidate[1].modules)))
    wired = root / "wired"
    folders = {module.key: Path(module.folder) for module in resolved.modules}
    write_whole(wired / PLACES_PATH, render_json_object(places_of(profile, ENGINE_SOURCE_ROOT, folders).to_dict()))
    return {**environ, PROFILE_FOLDER_VARIABLE: str(profile), WIRED_FOLDER_VARIABLE: str(wired)}


def unlisted_findings(folder: Path, profile_of: Optional[Path] = None) -> List[str]:
    """Run the scripted audits of a target in a session made for it, or for `profile_of` when given, and give the line of each finding that no exception covers, and of each exception that names no audit of the target."""
    with tempfile.TemporaryDirectory() as temporary:
        environ = session_environ(Path(os.path.realpath(temporary)), profile_of or folder)
        # Some audits read the process's own environment, so it is the session's too.
        with mock.patch.dict(os.environ, environ, clear=True):
            target, problem = runner.choose_target(str(folder), str(ENGINE_SOURCE_ROOT), environ)
            if target is None:
                return [problem]
            names = [name for name in runner.audits_of(target) if name not in LEFT_OUT_AUDITS]
            run, problem = runner.run_audits(str(folder), names, environ, root=str(ENGINE_SOURCE_ROOT))
        if run is None:
            return [problem]
        unknown = exceptions.unknown_audits(read_exceptions(target.folder)[0], runner.audits_of(target))
        return [findings_form.render_finding(finding) for finding in [*run.findings, *unknown]]


# CORE - TESTS ---------------------------------------------------------------- #


class PrinciplesTest(unittest.TestCase):
    """One test for each target, added below, and one that proves that the check can fail."""

    def assert_no_unlisted_finding(self, folder: Path, profile_of: Optional[Path] = None) -> None:
        """Fail with the findings of a target that no exception covers, as the audit prints them."""
        lines = unlisted_findings(folder, profile_of)
        if lines:
            self.fail("findings that no exception covers:\n" + "\n".join(lines))

    def test_a_planted_violation_fails_the_check(self) -> None:
        smallest = min(module_folders_in(ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME), key=lambda module: (sum(1 for path in module.rglob("*") if path.is_file()), module.name))
        with tempfile.TemporaryDirectory() as temporary:
            copy = Path(os.path.realpath(temporary)) / smallest.name
            shutil.copytree(smallest, copy, ignore=shutil.ignore_patterns("__pycache__"))
            readme = copy / "README.md"
            readme.write_text(readme.read_text(encoding="utf-8") + "\nWrite to pat" + "@" + "mail.co.\n", encoding="utf-8")
            with self.assertRaises(AssertionError) as failure:
                self.assert_no_unlisted_finding(copy, profile_of=smallest)
        self.assertIn("personal_data: README.md:", str(failure.exception))


def target_test(folder: Path) -> Callable[[PrinciplesTest], None]:
    """Give the test of one target."""

    def test(self: PrinciplesTest) -> None:
        self.assert_no_unlisted_finding(folder)

    return test


for test_name, target_folder in targets().items():
    setattr(PrinciplesTest, test_name, target_test(target_folder))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
