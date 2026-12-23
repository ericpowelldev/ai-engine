"""The audit `unnamed_forms`: each form of the engine's library that the code of a module uses and that the module's maintenance document does not name among the forms that others rely on."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

from baseline.file_names import LIB_FOLDER_NAME

from .findings import Finding
from .files import MAINTENANCE_FILE, read_lines, relative_name
from .python_code import imported_files, imports_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "unnamed_forms"

FORMS_FOLDER = (LIB_FOLDER_NAME, "forms")
# The section that lists the forms, and the next one of its level.
FORMS_HEADING = re.compile(r"^#+ .*\bforms\b", re.IGNORECASE)
HEADING = re.compile(r"^#{1,2} ")
# A document that the section points to, and the folder of all forms, by which the section speaks of every one.
POINTER = re.compile(r"[`(]([\w./-]+\.md)[`)#]")
# The words of a form's name that a text uses for other things too.
COMMON_WORDS = frozenset({"changes", "document", "line", "on", "part", "reader", "report", "text", "words"})
EVERY_FORM = re.compile(r"`lib/forms/?`")

MESSAGE = "the module uses the form {name} of lib/forms/, in {user}, and the section on the forms that others rely on does not name it"

# HELPERS ---------------------------------------------------------------- #


def forms_in(engine_root: Path) -> Dict[Path, str]:
    """Give the name of each file of the library that holds a form. One that another of them imports is a helper of the forms."""
    files = sorted(Path(engine_root).joinpath(*FORMS_FOLDER).glob("*.py"))
    helpers = {path for file in files for name in imports_of(parse_python(file)) for path in imported_files(name, file, [engine_root]).values()}
    return {path.resolve(): path.stem for path in files if path not in helpers}


def is_named(name: str, names: Sequence[str], section: str) -> bool:
    """Tell whether a section names a form: by its name, or in words, by one of its name that no other form has, as a singular or a plural."""
    own = [word for word in name.split("_") if word not in COMMON_WORDS]
    others = {word for other in names if other != name for word in other.split("_")}
    words = [word.rstrip("s") for word in own if word not in others] or own
    return re.search(rf"\b(?:{name}|(?:{'|'.join(words)})s?)\b", section, re.IGNORECASE) is not None


def section_on_forms(document: Path) -> str:
    """Give the text of the section of a maintenance document on the forms, or an empty text."""
    lines = read_lines(document)
    start = next((index for index, line in enumerate(lines) if FORMS_HEADING.match(line)), None)
    if start is None:
        return ""
    end = next((index for index in range(start + 1, len(lines)) if HEADING.match(lines[index])), len(lines))
    return "\n".join(lines[start + 1 : end])


# CORE - UNNAMED FORMS ---------------------------------------------------------------- #


def forms_used(files: Sequence[Path], forms: Dict[Path, str], engine_root: Path) -> Dict[str, Path]:
    """Give the forms that the Python files import, each with the first file that does."""
    found: Dict[str, Path] = {}
    for file in files:
        for name in imports_of(parse_python(file)):
            for path in imported_files(name, file, [engine_root]).values():
                if path.resolve() in forms:
                    found.setdefault(forms[path.resolve()], file)
    return found


def unnamed_form_findings(files: Sequence[Path], folder: Path, engine_root: Path) -> List[Finding]:
    """Report each form that the Python files of a module use and that neither the section of its maintenance document nor a document that the section points to names."""
    document = Path(folder) / MAINTENANCE_FILE
    section, forms = section_on_forms(document), forms_in(engine_root)
    if EVERY_FORM.search(section):
        return []
    pointed: Set[Path] = {Path(folder) / place for place in POINTER.findall(section)}
    more = "\n".join(line for path in sorted(pointed) for line in read_lines(path))
    names = sorted(forms.values())
    used: List[Tuple[str, Path]] = sorted(forms_used(files, forms, engine_root).items())
    return [
        Finding(AUDIT_NAME, MAINTENANCE_FILE, 0, MESSAGE.format(name=name, user=relative_name(folder, user)))
        for name, user in used
        if not is_named(name, names, section) and not re.search(rf"\b{name}\b", more)
    ]
