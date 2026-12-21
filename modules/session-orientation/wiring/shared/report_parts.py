"""Last connector: writes the parts file of the orientation report from the parts that modules handed, the part of the entry documents, and the options that choose and cut the parts."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List

from lib.files.python_file import load_python_file
from lib.forms.handed import handed_forms, is_text
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, orientation_report_part_problem
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

PARTS_FILE_MODULE = Path(__file__).resolve().parents[2] / "utils" / "report" / "parts_file.py"

# The handoff of this module's own brand wiring: one value per instruction file of a project, as `{"name": <file name>}`.
INSTRUCTION_FILES_HANDOFF = "instruction_files"

# The entry document that every project may have, after the instruction files of the brand.
README_NAME = "README.md"

ENTRY_DOCUMENTS_PART_NAME = "entry documents"
ENTRY_DOCUMENTS_SCRIPT = "entry-documents"

SHOWN_PARTS_OPTION = "shown_parts"
PART_CHARS_OPTION = "part_chars"

# The option checked by `check_options`, by its check.
OPTION_CHECKS = {PART_CHARS_OPTION: OptionCheck(is_count, "a whole number of zero or more")}

# HELPERS ---------------------------------------------------------------- #


def _parts_file_module():
    """Load the script folder's parts file module, which owns the form of the parts file."""
    return load_python_file(PARTS_FILE_MODULE, "session_orientation_parts_file")


def _source(context) -> str:
    """Name this module in an issue."""
    return context.issues.module_source(context.module_key)


def instruction_file_names(context) -> List[str]:
    """Give the file names handed under the instruction files, each once, in the order handed. A value that is no file name is an issue and is left out."""
    names: List[str] = []
    for value in context.handoffs.get(INSTRUCTION_FILES_HANDOFF):
        name = value.get("name") if isinstance(value, dict) else None
        if is_text(name) and "/" not in name and "\\" not in name:
            names.append(name)
        else:
            context.issues.add(_source(context), f"a value handed under {INSTRUCTION_FILES_HANDOFF} is no object with a file name, so it is left out")
    return list(dict.fromkeys(names))


def handed_parts(context) -> List[dict]:
    """Give the parts that modules handed, in the order handed. A value that is no part is an issue and is left out."""
    parts, problems = handed_forms(context.handoffs, ORIENTATION_REPORT_PART, orientation_report_part_problem)
    for problem in problems:
        context.issues.add(_source(context), f"{problem}, so it is left out")
    return parts


def shown_parts_option(context) -> List[str]:
    """Give the option of the parts that show. A value that is no list of texts is an issue, and then every part shows."""
    value: Any = context.options.get(SHOWN_PARTS_OPTION)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    context.issues.add(_source(context), f"the option {SHOWN_PARTS_OPTION} is not a list of texts, so every part shows")
    return []


def part_chars_option(context) -> int:
    """Give the option of the size limit of a part. A value that is no whole number of zero or more is an issue, and then the default applies."""
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(_source(context), problem)
    return checked.values[PART_CHARS_OPTION]


# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def write_report_parts(context) -> None:
    """Write the parts file: the handed parts in order, then the part of the entry documents, with the chosen parts and the size limit."""
    parts_file = _parts_file_module()
    entry_documents = build_script_part(ENTRY_DOCUMENTS_PART_NAME, context.module_folder, ENTRY_DOCUMENTS_SCRIPT, instruction_file_names(context) + [README_NAME])
    report_parts = parts_file.ReportParts(handed_parts(context) + [entry_documents], shown_parts_option(context), part_chars_option(context))
    context.writer.write(parts_file.parts_file_path(context.module_key), parts_file.render_parts(report_parts))
