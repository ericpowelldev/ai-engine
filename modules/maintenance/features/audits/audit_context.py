"""What every scripted audit receives."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from baseline.file_names import BASELINE_FOLDER_NAME, MODULES_FOLDER_NAME
from lib.documents.item import visible_items
from lib.names.names import same_folder

from .session import AuditSession
from .target import AuditTarget

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class AuditContext:
    """The inputs of an audit: what is audited, the engine's root, the session or None with why it cannot be read, the time limit of one test file in seconds, and the files and folders that limit the findings (none means no limit)."""

    target: AuditTarget
    engine_root: Path
    session: Optional[AuditSession]
    test_timeout_seconds: int
    session_problem: str = ""
    limits: Tuple[Path, ...] = ()

    @property
    def baseline_folder(self) -> Path:
        """Give the folder of the engine's baseline."""
        return self.engine_root / BASELINE_FOLDER_NAME

    @property
    def is_baseline(self) -> bool:
        """Tell whether the audited module is the engine's baseline."""
        return not self.target.is_engine and same_folder(self.target.folder, self.baseline_folder)

    @property
    def declaring_folder(self) -> Path:
        """Give the folder whose `module.json` declares what the audited code reads: the module's own, or for the engine, the baseline's."""
        return self.baseline_folder if self.target.is_engine else self.target.folder

    @property
    def stock_modules(self) -> List[Path]:
        """List the folders of the engine's own modules."""
        modules = self.engine_root / MODULES_FOLDER_NAME
        return [folder for folder in visible_items(modules) if folder.is_dir()] if modules.is_dir() else []

    @property
    def known_modules(self) -> List[Path]:
        """List the folders of the audited module, of the modules that the session loads, and of the engine's modules, each once."""
        audited = [] if self.target.is_engine else [self.target.folder]
        loaded = [folder for _key, folder in self.session.module_folders] if self.session is not None else []
        return list(dict.fromkeys(folder.resolve() for folder in (*audited, *loaded, *self.stock_modules)))

    def is_within_limits(self, path: Path) -> bool:
        """Tell whether a path is one of the limits or lies under one, and true for every path when there is no limit."""
        return not self.limits or any(path == limit or limit in path.parents for limit in self.limits)
