"""The place of a wired folder: `<launched profile>/.local/wired/<brand>/<name>/`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from baseline.file_names import LOCAL_FOLDER_NAME, WIRED_FOLDER_NAME

# CORE - WIRED FOLDER LOCATION ---------------------------------------------------------------- #


def wired_folder_name(profile_name: str, project_profile_name: Optional[str] = None) -> str:
    """Give the folder name of a run: the launched profile's name, or the project profile's name when one is laid over."""
    return project_profile_name or profile_name


def wired_folder_of(profile_folder: Path, brand: str, profile_name: str, project_profile_name: Optional[str] = None) -> Path:
    """Give the wired folder of a run for a brand, inside the launched profile's folder."""
    return Path(profile_folder) / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME / brand / wired_folder_name(profile_name, project_profile_name)
