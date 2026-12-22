"""The scripted audits that judge a module and the engine alike: each runs the same code on the files of its target."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import socket
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

from baseline.features.creating.module import TEMPLATE_PARTS
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME
from lib.audits import code_form, dead_code, file_name_literals, machine_paths, markdown_fences, named_paths, outside_places, personal_data, python_commands, repeated_functions, repeated_lines, writing
from lib.audits.brand_words import brand_words_in, module_product_words, product_words_in, product_words_of
from lib.audits.findings import Finding
from lib.audits.inventory import AUDITED_SUFFIXES, CODE_SUFFIXES, DOCUMENT_SUFFIXES, list_text_files, read_lines, relative_name
from lib.audits.neutral_parts import brands_of, neutral_engine_files, neutral_module_files

from .audit_context import AuditContext

# TYPES ---------------------------------------------------------------- #

Audit = Callable[[AuditContext], List[Finding]]

# CONSTANTS ---------------------------------------------------------------- #

BRAND_WORDS = "brand_words"
WORK_MARKERS = "work_markers"

# Shown before the path of a file of the engine that repeats something of a module.
ENGINE_PREFIX = "engine:"

PYTHON_SUFFIXES = (".py",)

# Each marker is written in two pieces so that this file does not hold the words it looks for.
MARKER_PATTERN = re.compile(r"\b(" + "|".join(("TO" "DO", "FIX" "ME", "X" "XX", "HA" "CK", "T" "BD", "W" "IP")) + r")\b")

# HELPERS ---------------------------------------------------------------- #


def work_marker_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the files that holds a marker of unfinished work, as a whole upper case word."""
    return [
        Finding(WORK_MARKERS, relative_name(folder, path), number, f"the marker {found.group(1)} marks unfinished work")
        for path in files
        for number, line in enumerate(read_lines(path), start=1)
        for found in [MARKER_PATTERN.search(line)]
        if found
    ]


def _on_files(find: Callable[[Sequence[Path], Path], List[Finding]], **chosen: object) -> Audit:
    """Give the audit that judges each file of the target alone, on the files chosen."""
    return lambda context: find(context.target.files(**chosen), context.target.folder)


def _engine_files(context: AuditContext, folders: Sequence[str], suffixes: Tuple[str, ...]) -> List[Path]:
    """List the engine's files, tests left out, that a module's own are compared with: those of the folders named that are not the module's. An engine is compared with itself alone."""
    if context.target.is_engine:
        return []
    files = [path for name in folders for path in list_text_files(context.engine_root / name, suffixes, with_tests=False)]
    return [path for path in files if not path.resolve().is_relative_to(context.target.folder)]


# CORE - AUDITS ---------------------------------------------------------------- #


def find_brand_words(context: AuditContext) -> List[Finding]:
    """Report each line of a neutral part of the target that names a brand, or holds a product word that a brand's agent module lists."""
    folder, modules = context.target.folder, context.known_modules
    brands, words = brands_of(modules), product_words_of(modules)
    if context.target.is_engine:
        files = neutral_engine_files(folder, brands)
    else:
        files, words = neutral_module_files(folder, brands), module_product_words(words)
    return [
        Finding(BRAND_WORDS, relative_name(folder, word.path), word.line, f"names the product word {word.product_word} of the brand {word.brand}" if word.product_word else f"names the brand {word.brand}, in a part that names none")
        for word in brand_words_in(files, brands) + product_words_in(files, folder, words)
    ]


def find_dead_code(context: AuditContext) -> List[Finding]:
    """Report each function of the target that no line of the engine's code, its modules included, or of the target names."""
    return dead_code.dead_code_findings(context.target.files(CODE_SUFFIXES), list_text_files(context.engine_root, CODE_SUFFIXES), context.target.folder)


def find_file_name_literals(context: AuditContext) -> List[Finding]:
    """Report each file or folder name of the engine that the target's code types."""
    names_file = context.engine_root / file_name_literals.NAMES_FILE_LABEL
    return file_name_literals.file_name_literal_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, names_file)


def find_machine_paths(context: AuditContext) -> List[Finding]:
    """Report each line of the target's text files, fixtures included, that names a home folder or this machine."""
    return machine_paths.machine_path_findings(context.target.files(with_fixtures=True), context.target.folder, machine_paths.host_values(socket.gethostname()))


def find_named_paths(context: AuditContext) -> List[Finding]:
    """Report each path that a document of the target names and that does not exist."""
    folder = context.target.folder
    return named_paths.named_path_findings(context.target.files(DOCUMENT_SUFFIXES), folder, list(dict.fromkeys((folder, context.engine_root))))


def find_repeated_functions(context: AuditContext) -> List[Finding]:
    """Report each function of the target whose body another file repeats: one of the target, or for a module, of the baseline or the library."""
    files = context.target.files(PYTHON_SUFFIXES, with_tests=False)
    others = _engine_files(context, (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME), PYTHON_SUFFIXES)
    return repeated_functions.repeated_function_findings(files, context.target.folder, others, context.engine_root, ENGINE_PREFIX)


def find_repeated_lines(context: AuditContext) -> List[Finding]:
    """Report each long line that appears twice: among the engine's documents, or among a module's audited files, or also in a document of the engine or of its modules."""
    suffixes = DOCUMENT_SUFFIXES if context.target.is_engine else AUDITED_SUFFIXES
    # A repeated line is found at its first place, so the files inside the limits come first.
    files = sorted(context.target.files(suffixes, with_tests=False), key=lambda path: not context.is_within_limits(path))
    templates = list_text_files(context.engine_root.joinpath(*TEMPLATE_PARTS), DOCUMENT_SUFFIXES)
    return repeated_lines.repeated_line_findings(files, context.target.folder, _engine_files(context, ("",), DOCUMENT_SUFFIXES), context.engine_root, ENGINE_PREFIX, templates)


# The audits by name, in the order they run.
SHARED_AUDITS: Dict[str, Audit] = {
    BRAND_WORDS: find_brand_words,
    code_form.AUDIT_NAME: _on_files(code_form.code_form_findings, suffixes=CODE_SUFFIXES),
    dead_code.AUDIT_NAME: find_dead_code,
    file_name_literals.AUDIT_NAME: find_file_name_literals,
    machine_paths.AUDIT_NAME: find_machine_paths,
    markdown_fences.AUDIT_NAME: _on_files(markdown_fences.markdown_fence_findings, suffixes=DOCUMENT_SUFFIXES),
    named_paths.AUDIT_NAME: find_named_paths,
    outside_places.AUDIT_NAME: _on_files(outside_places.outside_place_findings, suffixes=CODE_SUFFIXES, with_tests=False),
    personal_data.AUDIT_NAME: _on_files(personal_data.personal_data_findings, with_fixtures=True),
    python_commands.AUDIT_NAME: _on_files(python_commands.python_command_findings, suffixes=DOCUMENT_SUFFIXES),
    repeated_functions.AUDIT_NAME: find_repeated_functions,
    repeated_lines.AUDIT_NAME: find_repeated_lines,
    WORK_MARKERS: _on_files(work_marker_findings, suffixes=AUDITED_SUFFIXES),
    writing.AUDIT_NAME: _on_files(writing.writing_findings, with_fixtures=True),
}
