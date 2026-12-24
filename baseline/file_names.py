"""The names of the engine's files and folders, of a profile's, and of a module's `module.json`, each stated once, with the engine's root. The folders inside a module are named by the code that reads them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os

# CONSTANTS ---------------------------------------------------------------- #

# A profile
PROFILE_FILE_NAME = "profile.json"

# The keys of a profile file
PROFILE_NAME_KEY = "name"
PROFILE_DESCRIPTION_KEY = "description"
PROFILE_EXTENDS_KEY = "extends"
PROFILE_MODULES_KEY = "modules"
PROFILE_LOAD_ORDER_KEY = "load_order"
PROFILE_LIMITS_KEY = "limits"
PROFILE_CONFIGURATION_KEY = "configuration"

# The mark in a load order that stands for every inherited module that the list does not name
INHERITED_MODULES_MARK = "..."

# The envs of one machine, in a profile's `.local/`, and its two keys
ENV_FILE_NAME = "env.json"
ENVS_KEY = "envs"
SECRETS_KEY = "secrets"

# The folder of a process folder that holds one file per machine
MACHINES_FOLDER_NAME = "machines"

# The folders inside a profile's `.local/`
LOCAL_FOLDER_NAME = ".local"
AI_FOLDER_NAME = "ai"
SESSIONS_FOLDER_NAME = "sessions"
MODULE_DATA_FOLDER_NAME = "modules"
PROJECTS_FOLDER_NAME = "projects"

# The folder of the engine's own files in a wired folder, and the folder of the document copies in it
WIRED_ENGINE_FOLDER_NAME = "engine"
COPIES_FOLDER_NAME = "documents"

# The files that the wiring leaves there, as paths from the wired folder
LAUNCH_FACTS_PATH = f"{WIRED_ENGINE_FOLDER_NAME}/launch-facts.json"
PLACES_PATH = f"{WIRED_ENGINE_FOLDER_NAME}/places.json"
WIRING_LOG_PATH = f"{WIRED_ENGINE_FOLDER_NAME}/wiring-log.json"

# A project's own profile and module
PROJECT_PROFILE_FOLDER_NAME = ".profile"
PROJECT_MODULE_FOLDER_NAME = ".module"

# A module
MODULE_FILE_NAME = "module.json"

# The engine's version file, at its root
ENGINE_VERSION_FILE_NAME = "version.json"
CHANGELOG_FILE_NAME = "changelog.md"

# The package of the entry script's words: one module per word, its hyphens as underscores
SCRIPTS_PACKAGE = "baseline.features.entry.scripts"

# The engine's folders
BASELINE_FOLDER_NAME = "baseline"
LIB_FOLDER_NAME = "lib"
MODULES_FOLDER_NAME = "modules"
PROFILES_FOLDER_NAME = "profiles"
STOCK_PROFILE_FOLDER_NAME = "stock"
TEMPLATES_FOLDER_NAME = "templates"

# The engine's own `.local/` folder
ENGINE_BIN_FOLDER_NAME = "bin"
KNOWN_PROFILES_FILE_NAME = "profiles.json"
# The key of the list of entries in the known profiles file
KNOWN_PROFILES_KEY = "profiles"
RECORD_FILE_NAME = "record.json"

# HELPERS ---------------------------------------------------------------- #


def engine_root_of(module_file: str) -> str:
    """Give the engine's root for the file `baseline/file_names.py`: an absolute path with symlinks kept as they are."""
    return os.path.dirname(os.path.dirname(os.path.abspath(module_file)))


def stock_profile_folder_of(engine_root: str) -> str:
    """Give the folder of the engine's own profile under an engine's root."""
    return os.path.join(str(engine_root), PROFILES_FOLDER_NAME, STOCK_PROFILE_FOLDER_NAME)


# CORE - ENGINE PATHS ---------------------------------------------------------------- #

# The engine's root, an absolute path that keeps symlinks as they are
ENGINE_ROOT = engine_root_of(__file__)

# The engine's own profile, which ends the chain of every profile
STOCK_PROFILE_FOLDER = stock_profile_folder_of(ENGINE_ROOT)
