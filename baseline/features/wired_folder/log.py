"""The wiring's log: the profile, the project's profile with its folder, and the brand of a run, the files it wrote, its wiring issues, and the amendments that changed no text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional

from lib.files.files import read_json_object

# TYPES ---------------------------------------------------------------- #


@dataclass
class WiringLog:
    """What one wiring run did in one wired folder. A run with no project's profile has `None` for it and for its folder."""

    brand: str = ""
    profile: str = ""
    project_profile: Optional[str] = None
    project_profile_folder: Optional[str] = None
    files: List[dict] = field(default_factory=list)
    issues: List[dict] = field(default_factory=list)
    unapplied_amendments: List[str] = field(default_factory=list)

    def add_file(self, path: str, module: str, connector: str, sha256: str = "", value: Any = None) -> None:
        """Record a wired file with the fingerprint of its text and a value of plain JSON data, each when given, replacing an earlier record of the same path."""
        self.drop_file(path)
        item = {"path": path, "module": module, "connector": connector}
        if sha256:
            item["sha256"] = sha256
        if value is not None:
            item["value"] = value
        self.files.append(item)

    def drop_file(self, path: str) -> None:
        """Remove the record of a wired file, when it has one."""
        self.files = [item for item in self.files if item["path"] != path]

    def value_of(self, path: str) -> Any:
        """Give the value kept with a wired file, or None when the file is not logged or has none."""
        return next((item.get("value") for item in self.files if item["path"] == path), None)

    def file_paths(self) -> List[str]:
        """List the logged files' paths, relative to the wired folder."""
        return [item["path"] for item in self.files]

    def carry_forward(self, previous: Optional["WiringLog"], module: str, connector: Optional[str] = None) -> None:
        """Keep the files that the previous log lists for a module, or for one connector of it."""
        if previous is None:
            return
        logged = set(self.file_paths())
        for item in previous.files:
            if _is_of(item, module, connector) and item["path"] not in logged:
                self.files.append(item)

    def merged_with(self, previous: Optional["WiringLog"]) -> "WiringLog":
        """Return a log that lists this run's entries and every other entry of the previous log."""
        merged = WiringLog(
            brand=self.brand,
            profile=self.profile,
            project_profile=self.project_profile,
            project_profile_folder=self.project_profile_folder,
            files=list(self.files),
            issues=list(self.issues),
            unapplied_amendments=list(self.unapplied_amendments),
        )
        if previous is not None:
            logged = set(self.file_paths())
            merged.files += [item for item in previous.files if item["path"] not in logged]
        return merged

    def to_dict(self) -> dict:
        """Return the log as plain data."""
        return {
            "brand": self.brand,
            "profile": self.profile,
            "project_profile": self.project_profile,
            "project_profile_folder": self.project_profile_folder,
            "files": self.files,
            "issues": self.issues,
            "unapplied_amendments": self.unapplied_amendments,
        }


# HELPERS ---------------------------------------------------------------- #


def _is_of(item: dict, module: str, connector: Optional[str]) -> bool:
    """Tell whether a logged entry belongs to a module, or to one connector of it."""
    return item.get("module") == module and (connector is None or item.get("connector") == connector)


# CORE - WIRING LOG ---------------------------------------------------------------- #


def fingerprint(data: bytes) -> str:
    """Give the `sha256` fingerprint of a file's bytes as hexadecimal text."""
    return hashlib.sha256(data).hexdigest()


def read_log(path: Path) -> Optional[WiringLog]:
    """Read a wiring's log file, giving None when it is absent or unusable."""
    try:
        data = read_json_object(path)
    except (OSError, ValueError):
        return None
    files = data.get("files")
    issues = data.get("issues")
    unapplied = data.get("unapplied_amendments")
    project_profile = data.get("project_profile")
    project_profile_folder = data.get("project_profile_folder")
    return WiringLog(
        brand=str(data.get("brand", "")),
        profile=str(data.get("profile", "")),
        project_profile=project_profile if isinstance(project_profile, str) else None,
        project_profile_folder=project_profile_folder if isinstance(project_profile_folder, str) else None,
        files=[item for item in files if isinstance(item, dict) and isinstance(item.get("path"), str)] if isinstance(files, list) else [],
        issues=list(issues) if isinstance(issues, list) else [],
        unapplied_amendments=list(unapplied) if isinstance(unapplied, list) else [],
    )


def log_text(log: WiringLog) -> str:
    """Render the log as the text that is written."""
    return json.dumps(log.to_dict(), indent=2, sort_keys=True, default=str) + "\n"
