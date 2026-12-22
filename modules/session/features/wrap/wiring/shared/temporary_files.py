"""Hand connector: hands a piece of the always-on text that names the profile's folder for temporary files, and says to ask where a file that is kept goes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text

# CONSTANTS ---------------------------------------------------------------- #

TEMPORARY_FOLDER_NAME = "~tmp"
HEADING = "## Where files go"
# The place of the text in the always-on text, a lower place coming first.
PLACE = 45

# HELPERS ---------------------------------------------------------------- #


def temporary_folder(profile_folder: str) -> Path:
    """Give the folder for the temporary files of a profile's sessions."""
    return Path(profile_folder) / LOCAL_FOLDER_NAME / TEMPORARY_FOLDER_NAME


def files_text(folder: Path) -> str:
    """Write the text: where a temporary file goes, and what to do with a file that is kept."""
    return "\n".join(
        (
            HEADING,
            "",
            f"- **A temporary file,** such as a test file, a throwaway script, or a log, goes in `{folder.as_posix()}`, and nowhere else. Create the folder when it is missing, quote its path in a shell command, and remove the file once it has served.",
            f"- **The rest of `{folder.parent.name}/`** is never a place for a file of your own, and a test never writes there.",
            "- **A file that is kept** goes where the architect, the project, or the task's own instructions say. When none of them says, ask where to put it.",
        )
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_temporary_files_text(context) -> None:
    """Hand the text as a piece of the always-on text."""
    folder = temporary_folder(context.places.profile_folder)
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(files_text(folder), PLACE))
