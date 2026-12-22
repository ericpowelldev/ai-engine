"""The place of a wired folder inside the launched profile's `.local/`: `wired/<brand>/` for the profile alone, and `projects/<project key>/wired/<brand>/` with a project's profile laid over it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from baseline.file_names import LOCAL_FOLDER_NAME, PROJECTS_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRED_FOLDER_NAME, WIRING_LOG_FILE_NAME
from lib.names.names import path_key, real_path

# CORE - WIRED FOLDER LOCATION ---------------------------------------------------------------- #


def project_key(project_profile_folder: str) -> str:
    """Give the key of a project's wired folders: the path key of the folder that holds the project's `.profile/`, or of the profile folder itself when its final name is another."""
    folder = real_path(project_profile_folder)
    if os.path.basename(folder) == PROJECT_PROFILE_FOLDER_NAME:
        folder = os.path.dirname(folder)
    return path_key(folder)


def wired_folder_of(profile_folder: Path, brand: str, project_profile_folder: Optional[str] = None) -> Path:
    """Give the wired folder of a run for a brand inside the launched profile's `.local/`: its own for the profile alone, and the project's with a project's profile laid over it."""
    local = Path(profile_folder) / LOCAL_FOLDER_NAME
    if project_profile_folder is None:
        return local / WIRED_FOLDER_NAME / brand
    return local / PROJECTS_FOLDER_NAME / project_key(project_profile_folder) / WIRED_FOLDER_NAME / brand


def wired_folders_in(profile_folder: Path, brand: Optional[str] = None) -> List[Path]:
    """List each wired folder of a profile that holds a wiring's log: its own, then each project's, each group in path order, only those of one brand when it is named."""
    local = Path(profile_folder) / LOCAL_FOLDER_NAME
    brand_pattern = brand if brand is not None else "*"
    own = sorted((local / WIRED_FOLDER_NAME).glob(f"{brand_pattern}/{WIRING_LOG_FILE_NAME}"))
    projects = sorted((local / PROJECTS_FOLDER_NAME).glob(f"*/{WIRED_FOLDER_NAME}/{brand_pattern}/{WIRING_LOG_FILE_NAME}"))
    return [log.parent for log in own + projects]
