"""The places file of a wired folder: where the profile, its `.local/` folders, the project's profile, the engine, and each loaded module are, and the name that each loaded module has in the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Mapping, Optional

from baseline.file_names import COPIES_FOLDER_NAME, LOCAL_FOLDER_NAME, MODULE_DATA_FOLDER_NAME, MODULES_FOLDER_NAME, PLACES_PATH, STATE_FOLDER_NAME, WIRED_ENGINE_FOLDER_NAME
from baseline.features.wired_folder.writer import ConnectorWriter
from lib.files.files import read_json_object_or_problem, render_json_object
from lib.names.names import is_valid_path_name, module_names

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
    module_names: Dict[str, str] = field(default_factory=dict)

    def wired_module_folder(self, module_key: str) -> str:
        """Give the folder of a loaded module's files, as a path from the wired folder."""
        return f"{WIRED_ENGINE_FOLDER_NAME}/{MODULES_FOLDER_NAME}/{self._module_name(module_key)}"

    def wired_module_file(self, module_key: str, file_name: str) -> str:
        """Give the place of a loaded module's file, as a path from the wired folder."""
        return f"{self.wired_module_folder(module_key)}/{file_name}"

    def wired_documents_folder(self, module_key: str) -> str:
        """Give the folder of a loaded module's document copies, as a path from the wired folder."""
        return f"{WIRED_ENGINE_FOLDER_NAME}/{COPIES_FOLDER_NAME}/{self._module_name(module_key)}"

    def _module_name(self, module_key: str) -> str:
        """Give a loaded module's name in the wired folder, raising PlacesError for a module that the places do not list."""
        if module_key not in self.module_names:
            raise PlacesError(f"the places list no module with the key {module_key!r}")
        return self.module_names[module_key]

    def to_dict(self) -> dict:
        """Return the places as plain data."""
        return {
            "profile_folder": self.profile_folder,
            "state_folder": self.state_folder,
            "module_data_folder": self.module_data_folder,
            "project_profile_folder": self.project_profile_folder,
            "engine_root": self.engine_root,
            "module_folders": dict(self.module_folders),
            "module_names": dict(self.module_names),
        }


# CONSTANTS ---------------------------------------------------------------- #

TEXT_FIELDS = ("profile_folder", "state_folder", "module_data_folder", "engine_root")

# HELPERS ---------------------------------------------------------------- #


def _are_module_names(names: object, module_folders: Mapping[str, str]) -> bool:
    """Tell whether a value gives each loaded module one safe folder name that no other module has."""
    if not isinstance(names, dict) or set(names) != set(module_folders):
        return False
    return all(is_valid_path_name(name) for name in names.values()) and len(set(names.values())) == len(names)


# CORE - PLACES FILE ---------------------------------------------------------------- #


def places_of(
    profile_folder: Path,
    engine_root: Path,
    module_folders: Dict[str, Path],
    project_profile_folder: Optional[Path] = None,
) -> Places:
    """Give the places of a run: the `.local/` folders come from the profile's folder, each module's folder is kept by its module key, and its name in the wired folder comes from its folder."""
    local = Path(profile_folder) / LOCAL_FOLDER_NAME
    return Places(
        profile_folder=str(profile_folder),
        state_folder=str(local / STATE_FOLDER_NAME),
        module_data_folder=str(local / MODULE_DATA_FOLDER_NAME),
        project_profile_folder=str(project_profile_folder) if project_profile_folder is not None else None,
        engine_root=str(engine_root),
        module_folders={name: str(folder) for name, folder in module_folders.items()},
        module_names=module_names(module_folders),
    )


def write_places(writer: ConnectorWriter, places: Places) -> bool:
    """Write the places file into the wired folder through the writer, giving True when it differs from the disk."""
    return writer.write(PLACES_PATH, render_json_object(places.to_dict()))


def read_places(wired_folder: Path) -> Places:
    """Read the places file of a wired folder, raising PlacesError when it is missing or does not hold the places."""
    path = Path(wired_folder) / PLACES_PATH
    data, problem = read_json_object_or_problem(path)
    if data is None:
        raise PlacesError(f"{path}: {problem}")
    for name in TEXT_FIELDS:
        if not isinstance(data.get(name), str):
            raise PlacesError(f"{path} has no text for {name!r}")
    project = data.get("project_profile_folder")
    modules = data.get("module_folders")
    if project is not None and not isinstance(project, str):
        raise PlacesError(f"{path} has no text or null for 'project_profile_folder'")
    if not isinstance(modules, dict) or not all(isinstance(value, str) for value in modules.values()):
        raise PlacesError(f"{path} has no folders for 'module_folders'")
    names = data.get("module_names")
    if not _are_module_names(names, modules):
        raise PlacesError(f"{path} has no name of its own for each module in 'module_names'")
    return Places(
        profile_folder=data["profile_folder"],
        state_folder=data["state_folder"],
        module_data_folder=data["module_data_folder"],
        project_profile_folder=project,
        engine_root=data["engine_root"],
        module_folders=dict(modules),
        module_names=dict(names),
    )


def find_module_file(wired_folder: Path, module_key: str, file_name: str) -> Optional[Path]:
    """Give the path of a module's file in a wired folder, or None when the places file is unusable or does not list the module."""
    try:
        return Path(wired_folder) / read_places(wired_folder).wired_module_file(module_key, file_name)
    except PlacesError:
        return None
