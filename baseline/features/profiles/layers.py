"""Read what the files of a launched profile state, before anything is resolved: its chain, a project's profile laid over it, and their env files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Mapping, Optional, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.profiles.chain import read_chain
from baseline.features.profiles.env_file import EnvFile, read_env_file
from baseline.features.profiles.profile_file import ProfileFile, read_profile_file
from baseline.file_names import PROJECT_PROFILE_FOLDER_NAME

# TYPES ---------------------------------------------------------------- #


class LaidProfiles:
    """What holds a chain (base first) and a project's profile laid over it."""

    chain: List[ProfileFile]
    project_profile: Optional[ProfileFile]

    @property
    def profiles(self) -> List[ProfileFile]:
        """List the profiles from the engine's own to the project's, each laid over the ones before it."""
        return [*self.chain, *([self.project_profile] if self.project_profile is not None else [])]


@dataclass
class ProfileLayers(LaidProfiles):
    """What the files of a launched profile state before anything is resolved: its chain (base first), a project's profile laid over it, and their env files in the same order."""

    chain: List[ProfileFile]
    project_profile: Optional[ProfileFile] = None
    env_files: List[EnvFile] = field(default_factory=list)


# CORE - PROFILE LAYERS ---------------------------------------------------------------- #


def launched_and_project(folder: str, stock_folder: str) -> Tuple[str, Optional[str]]:
    """Give the launched folder and the project's folder by which a profile is read by itself: a project's profile is laid over the engine's own, since it is never launched."""
    folder = os.path.abspath(folder)
    return (stock_folder, folder) if os.path.basename(folder) == PROJECT_PROFILE_FOLDER_NAME else (folder, None)


def read_layers(
    launched_folder: str, project_folder: Optional[str], stock_folder: str, home_folder: str, engine_root: str, issues: Issues, environ: Mapping[str, str]
) -> ProfileLayers:
    """Read the chain of a launched profile and the project's profile when given, whose `extends` is never followed, with their env files."""
    chain = read_chain(launched_folder, stock_folder, home_folder, engine_root, issues, environ)
    layers = ProfileLayers(chain=chain.profiles, env_files=chain.env_files)
    if project_folder is not None:
        layers.project_profile = read_profile_file(project_folder, issues)
    if layers.project_profile is not None:
        env_file = read_env_file(layers.project_profile.folder, issues)
        layers.env_files += [env_file] if env_file is not None else []
    return layers
