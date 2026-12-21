"""Tests that every module of the engine is in its form: its `module.json` states none of the fields that the engine reads from elsewhere and the engine version of the engine, and it has its README and its maintenance document."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import List

from baseline.file_names import ENGINE_ROOT as BASE_ENGINE_ROOT, ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(BASE_ENGINE_ROOT)
MODULES_FOLDER = ENGINE_ROOT / MODULES_FOLDER_NAME
SKIPPED_FOLDER_NAMES = ("__pycache__",)

REQUIRED_MODULE_DOCUMENTS = ("MAINTENANCE.md", "README.md")
FORBIDDEN_MODULE_FIELDS = ("dependencies", "enabled", "role", "type", "version")

# HELPERS ---------------------------------------------------------------- #


def module_folders() -> List[Path]:
    """List the folders of the engine's modules, in name order, leaving out caches and hidden folders."""
    return sorted(path for path in MODULES_FOLDER.iterdir() if path.is_dir() and path.name not in SKIPPED_FOLDER_NAMES and not path.name.startswith("."))


# CORE - MODULE LAYOUT TESTS ---------------------------------------------------------------- #


class ModuleLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.modules = module_folders()

    def test_each_module_json_states_no_type_role_dependencies_version_or_enabled(self) -> None:
        found = []
        for module in self.modules:
            declaration = json.loads((module / MODULE_FILE_NAME).read_text(encoding="utf-8"))
            found += [f"{module.name}: {field}" for field in FORBIDDEN_MODULE_FIELDS if field in declaration]
        self.assertEqual([], found)

    def test_each_module_json_states_the_engine_version_of_the_engine(self) -> None:
        engine_version = json.loads((ENGINE_ROOT / ENGINE_VERSION_FILE_NAME).read_text(encoding="utf-8"))["version"]
        found = []
        for module in self.modules:
            declaration = json.loads((module / MODULE_FILE_NAME).read_text(encoding="utf-8"))
            if declaration.get("engine_version") != engine_version:
                found.append(f"{module.name}: {declaration.get('engine_version')}")
        self.assertEqual([], found)

    def test_each_module_has_its_readme_and_maintenance_document(self) -> None:
        missing = [f"{module.name}/{name}" for module in self.modules for name in REQUIRED_MODULE_DOCUMENTS if not (module / name).is_file()]
        self.assertEqual([], missing)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
