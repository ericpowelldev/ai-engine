"""Hand connectors: hand the text that names the profile's folder for temporary files, as a piece of the always-on text that says to ask where a file that is kept goes, and as a part for a worker that says to name such a file in the report."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

TEMPORARY_FOLDER_NAME = "~tmp"
HEADING = "## Where files go"
# The content-type of the part for a worker, by which a tier carries it.
WORKER_CONTENT_TYPE = "temporary-files"
MAIN_KEPT_FILE_LINE = "- A file to keep goes where the architect, the project, or the task says. When none does, ask."
WORKER_KEPT_FILE_LINE = "- A file to keep goes where the brief says. When it says nothing, leave the file in that folder and name it in your report."
# The place of the text in the always-on text, a lower place coming first.
PLACE = 45

# HELPERS ---------------------------------------------------------------- #


def temporary_folder(profile_folder: str) -> Path:
    """Give the folder for the temporary files of a profile's sessions."""
    return Path(profile_folder) / LOCAL_FOLDER_NAME / TEMPORARY_FOLDER_NAME


def files_text(folder: Path, kept_file_line: str) -> str:
    """Write the text: where a temporary file goes, and the line on a file that is kept."""
    return "\n".join(
        (
            HEADING,
            "",
            f"- A temporary file, such as a test, a script, or a log, goes only in `{folder.as_posix()}`. Create the folder when it is missing, quote its path, and delete the file after use.",
            f"- Nothing else of yours or of a test goes in `{folder.parent.name}/`.",
            kept_file_line,
        )
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_temporary_files_text(context) -> None:
    """Hand the text as a piece of the always-on text."""
    folder = temporary_folder(context.places.profile_folder)
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(files_text(folder, MAIN_KEPT_FILE_LINE), PLACE))


def hand_worker_files_text(context) -> None:
    """Hand the text in the words for a worker as a part for a worker."""
    folder = temporary_folder(context.places.profile_folder)
    context.handoffs.hand(WORKER_PART, build_worker_part(WORKER_CONTENT_TYPE, files_text(folder, WORKER_KEPT_FILE_LINE)))
