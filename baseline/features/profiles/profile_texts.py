"""Fill `{{ENV:<name>}}` in the two texts that say what a profile is, its `name` and its `description`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses

from baseline.features.issues.issues import Issues
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.envs import ResolvedEnvs
from baseline.features.profiles.profile_file import ProfileFile, default_profile_name
from baseline.file_names import PROFILE_DESCRIPTION_KEY, PROFILE_NAME_KEY
from lib.documents.value_text import value_text

# HELPERS ---------------------------------------------------------------- #


def _filled_text(filler: EnvFiller, text: str, key: str) -> str:
    """Give a text of a profile filled, or an empty one when it is left out."""
    filled = filler.fill(text, key)
    return "" if filled is LEFT_OUT else value_text(filled)


# CORE - PROFILE TEXTS ---------------------------------------------------------------- #


def with_filled_texts(profile: ProfileFile, envs: ResolvedEnvs, issues: Issues) -> ProfileFile:
    """Give a profile with its name and description filled. A name without a value falls back to the folder's name, and the texts as stated are kept beside the filled ones. The envs must know every secret, or a secret is filled in."""
    filler = EnvFiller(envs, profile.file, issues)
    return dataclasses.replace(
        profile,
        name=_filled_text(filler, profile.name, PROFILE_NAME_KEY).strip() or default_profile_name(profile.folder),
        description=_filled_text(filler, profile.description, PROFILE_DESCRIPTION_KEY),
        stated_texts={PROFILE_NAME_KEY: profile.name, PROFILE_DESCRIPTION_KEY: profile.description},
    )
