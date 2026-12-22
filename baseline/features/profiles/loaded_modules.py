"""Load the modules of a load order: read the `module.json` of each entry that is on, and give each other entry with the reason it does not load."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from baseline.features.issues.issues import Issues, module_text
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME, FEATURES_KEY, ModuleDeclaration, read_declaration
from baseline.features.modules.engine_version import Version
from baseline.features.profiles.load_order import FIELD_ENABLED, LoadOrderEntry
from baseline.file_names import MODULE_FILE_NAME
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class SkippedEntry:
    """An entry of the load order that does not load: its folder, the file that decides it, and why."""

    path: str
    file: str
    reason: str


@dataclass
class LoadedModule:
    """A module that loads: its module key (made from its folder's path), its folder, its declaration, its entry, its settings with the source of each value, and its label (the `name` of its `module.json`, or None)."""

    key: str
    folder: str
    declaration: ModuleDeclaration
    entry: LoadOrderEntry
    settings: dict = field(default_factory=dict)
    setting_sources: Dict[str, str] = field(default_factory=dict)
    label: Optional[str] = None

    @property
    def features(self) -> Dict[str, bool]:
        """Give each feature of the module with whether it is on under this profile, in the order its `module.json` lists them."""
        switches = self.settings.get(FEATURES_KEY, {})
        return {name: switches.get(name, on) for name, on in self.declaration.features.items()}


# CONSTANTS ---------------------------------------------------------------- #

REASON_OFF = "off"
REASON_NOT_LISTED = "the load order leaves it out"
REASON_NO_MODULE = f"its folder holds no {MODULE_FILE_NAME}"
REASON_UNREADABLE = f"its {MODULE_FILE_NAME} cannot be used"

# HELPERS ---------------------------------------------------------------- #


def _report_unlisted_features(declaration: ModuleDeclaration, issues: Issues) -> None:
    """Report each folder of a module's `features/` that its `module.json` does not list, whose wiring never loads."""
    folder = declaration.folder / FEATURES_FOLDER_NAME
    if not folder.is_dir():
        return
    for item in sorted(folder.iterdir()):
        if item.is_dir() and not item.name.startswith((".", "_")) and item.name not in declaration.features:
            issues.add(f"module {module_text(declaration.folder, declaration.name)}", f"{FEATURES_FOLDER_NAME}/{item.name}/ is not listed in {FEATURES_KEY} of {MODULE_FILE_NAME}, so it does not load")


# CORE - LOADED MODULES ---------------------------------------------------------------- #


def load_modules(
    entries: List[LoadOrderEntry], engine_version: Version, issues: Issues
) -> Tuple[List[LoadedModule], List[SkippedEntry]]:
    """Give the modules that load, in order: each enabled entry with a usable `module.json`. Give the other entries as skipped."""
    modules: List[LoadedModule] = []
    skipped: List[SkippedEntry] = []
    for entry in entries:
        if not entry.enabled:
            skipped.append(SkippedEntry(entry.path, entry.sources.get(FIELD_ENABLED, ""), REASON_OFF))
            continue
        declaration = read_declaration(Path(entry.path), engine_version, issues)
        if declaration is None:
            skipped.append(SkippedEntry(entry.path, os.path.join(entry.path, MODULE_FILE_NAME), REASON_UNREADABLE))
            continue
        _report_unlisted_features(declaration, issues)
        modules.append(LoadedModule(key=path_key(entry.path), folder=entry.path, declaration=declaration, entry=entry, label=declaration.name or None))
    return modules, skipped
