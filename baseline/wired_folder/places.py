"""The places file of a wired folder: where the profile, its `.local/` folders, the project's profile, the engine, and each loaded module are."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

from baseline.file_names import LOCAL_FOLDER_NAME, MODULE_DATA_FOLDER_NAME, PLACES_FILE_NAME, STATE_FOLDER_NAME
from baseline.wired_folder.writer import ConnectorWriter
from lib.files.files import NotAnObjectError, read_json_object, render_json_object

# TYPES ---------------------------------------------------------------- #


class PlacesError(ValueError):
    """The places file of a wired folder is missing or unusable."""


@dataclass(frozen=True)
class Places:
    """The folders a script started in a session needs, as absolute paths. The project profile's folder is None when none is laid over."""

    profile_folder: str
    state_folder: str
    module_data_folder: str
    project_profile_folder: Optional[str]
    engine_root: str
    module_folders: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Return the places as plain data."""
        return {
            "profile_folder": self.profile_folder,
            "state_folder": self.state_folder,
            "module_data_folder": self.module_data_folder,
            "project_profile_folder": self.project_profile_folder,
            "engine_root": self.engine_root,
            "module_folders": dict(self.module_folders),
        }


# CONSTANTS ---------------------------------------------------------------- #

TEXT_FIELDS = ("profile_folder", "state_folder", "module_data_folder", "engine_root")

# CORE - PLACES FILE ---------------------------------------------------------------- #


def places_of(
    profile_folder: Path,
    engine_root: Path,
    module_folders: Dict[str, Path],
    project_profile_folder: Optional[Path] = None,
) -> Places:
    """Give the places of a run: the `.local/` folders come from the profile's folder, and each module's folder is named by its entry's name."""
    local = Path(profile_folder) / LOCAL_FOLDER_NAME
    return Places(
        profile_folder=str(profile_folder),
        state_folder=str(local / STATE_FOLDER_NAME),
        module_data_folder=str(local / MODULE_DATA_FOLDER_NAME),
        project_profile_folder=str(project_profile_folder) if project_profile_folder is not None else None,
        engine_root=str(engine_root),
        module_folders={name: str(folder) for name, folder in module_folders.items()},
    )


def write_places(writer: ConnectorWriter, places: Places) -> bool:
    """Write the places file into the wired folder through the writer, giving True when it differs from the disk."""
    return writer.write(PLACES_FILE_NAME, render_json_object(places.to_dict()))


def read_places(wired_folder: Path) -> Places:
    """Read the places file of a wired folder, raising PlacesError when it is missing or does not hold the places."""
    path = Path(wired_folder) / PLACES_FILE_NAME
    try:
        data = read_json_object(path)
    except NotAnObjectError as error:
        raise PlacesError(f"{path} does not hold an object") from error
    except (OSError, ValueError) as error:
        raise PlacesError(f"{path} cannot be read: {error}") from error
    for name in TEXT_FIELDS:
        if not isinstance(data.get(name), str):
            raise PlacesError(f"{path} has no text for {name!r}")
    project = data.get("project_profile_folder")
    modules = data.get("module_folders")
    if project is not None and not isinstance(project, str):
        raise PlacesError(f"{path} has no text or null for 'project_profile_folder'")
    if not isinstance(modules, dict) or not all(isinstance(value, str) for value in modules.values()):
        raise PlacesError(f"{path} has no folders for 'module_folders'")
    return Places(
        profile_folder=data["profile_folder"],
        state_folder=data["state_folder"],
        module_data_folder=data["module_data_folder"],
        project_profile_folder=project,
        engine_root=data["engine_root"],
        module_folders=dict(modules),
    )
