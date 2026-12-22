"""Follow the `extends` of a profile to the engine's own profile and give the chain, base first."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from typing import List, Optional

from baseline.features.issues.issues import Issues
from baseline.features.profiles.profile_file import ProfileFile, read_profile_file

# HELPERS ---------------------------------------------------------------- #


def _engine_profile(stock_folder: str, home_folder: str, engine_root: str, issues: Issues) -> ProfileFile:
    """Read the engine's own profile. When its file is unusable, a profile named for its folder stands in."""
    profile = read_profile_file(stock_folder, home_folder, engine_root, issues)
    if profile is not None:
        return profile
    return ProfileFile(folder=stock_folder, name=os.path.basename(stock_folder))


# CORE - PROFILE CHAIN ---------------------------------------------------------------- #


def read_chain(launched_folder: str, stock_folder: str, home_folder: str, engine_root: str, issues: Issues) -> List[ProfileFile]:
    """Give the chain of a profile, engine's own profile first and the launched profile last. A profile that is missing or comes back to one already in the chain sends the rest of the chain to the engine's own profile, with a warning."""
    stock_folder = os.path.abspath(stock_folder)
    chain: List[ProfileFile] = []
    seen = {stock_folder}
    folder: Optional[str] = os.path.abspath(launched_folder)
    while folder is not None and folder != stock_folder:
        seen.add(folder)
        profile = read_profile_file(folder, home_folder, engine_root, issues)
        if profile is None:
            issues.add(folder, "this profile cannot be read, so the chain goes on to the engine's own profile from here")
            break
        chain.append(profile)
        folder = profile.extends
        if folder is not None and folder in seen and folder != stock_folder:
            issues.add(profile.folder, f"extends {folder}, which is already in the chain, so the chain ends here")
            break
    chain.append(_engine_profile(stock_folder, home_folder, engine_root, issues))
    chain.reverse()
    return chain
