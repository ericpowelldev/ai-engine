"""The scripted audits that judge a module only, those that need no file of their own included."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Dict, List, Set

from baseline.features.modules.declaration import FEATURES_KEY
from baseline.file_names import LIB_FOLDER_NAME, MODULE_FILE_NAME
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE, SCRIPTS_FOLDER
from lib.documents.markers import WHEN, read_markers
from lib.options.options_table import START_LINE, replace_options_table

from .audit_context import AuditContext
from .declared import CONTENT_FOLDER, OPTIONS_FIELD, SCRIPTS_FIELD, declared_object, option_names, table_options
from .layout import LAYOUT, find_layout
from .module_imports import MODULE_IMPORTS, find_module_imports
from .references import REFERENCES, find_references
from .rules import foreign_scripts, loads_by_path, missing_tests, option_owners, scripts_by_path, system_checks, unnamed_forms
from .rules.findings import Finding
from .rules.files import AUDITED_SUFFIXES, CODE_SUFFIXES, DOCS_FOLDER, MAINTENANCE_FILE, list_text_files, read_lines
from .rules.python_code import PYTHON_SUFFIXES
from .shared_audits import Audit
from .wired_copy import NAME_CLASHES, VALIDITY, find_name_clashes, find_validity

# CONSTANTS ---------------------------------------------------------------- #

OPTIONS_TABLE = "options_table"
UNUSED_OPTIONS = "unused_options"
# The kinds of files of the content whose texts can hold a command.
TEXTS_WITH_COMMANDS = (".json", MARKDOWN_SUFFIX)
# A constant of Python that holds one name, such as `WAIT_OPTION = "wait_seconds"`.
NAME_CONSTANT = re.compile(r"^([A-Z][A-Z0-9_]*) = [\"'](\w+)[\"']$")

# The audits that judge the module as the session's profile loads it.
SESSION_AUDITS = (NAME_CLASHES, VALIDITY)

# HELPERS ---------------------------------------------------------------- #


def _library_constants(engine_root: Path) -> Dict[str, List[str]]:
    """Give, for each name that constants of the engine's library hold, the names of those constants."""
    found: Dict[str, List[str]] = {}
    for path in list_text_files(engine_root / LIB_FOLDER_NAME, PYTHON_SUFFIXES, with_tests=False):
        for constant, value in (match.groups() for match in map(NAME_CONSTANT.match, read_lines(path)) if match):
            found.setdefault(value, []).append(constant)
    return found


def _marked_options(context: AuditContext) -> Set[str]:
    """Give each option that a `when` marker in the markdown of the module's content names."""
    content = context.target.folder / CONTENT_FOLDER
    paths = [path for path in context.target.files((MARKDOWN_SUFFIX,), with_tests=False) if content in path.parents]
    return {marker.name for path in paths for marker in read_markers("\n".join(read_lines(path)))[0] if marker.kind == WHEN}


def _documents(context: AuditContext) -> List[Path]:
    """List the module's documents: the markdown of `docs/`, and each README and maintenance document outside the content."""
    folder = context.target.folder
    found = [(path, path.relative_to(folder)) for path in context.target.files((MARKDOWN_SUFFIX,), with_tests=False)]
    return [path for path, inside in found if inside.parts[0] != CONTENT_FOLDER and (inside.parts[0] == DOCS_FOLDER or inside.name in (README_FILE, MAINTENANCE_FILE))]


def _startable_scripts(module: Path) -> Set[str]:
    """Give the file names of the scripts that the entry script can start in a module: those of `module.json`, and the code of its `scripts/` folders."""
    declared = declared_object(module).get(SCRIPTS_FIELD)
    named = {PurePosixPath(path).name for path in declared.values() if isinstance(path, str)} if isinstance(declared, dict) else set()
    code = list_text_files(module, CODE_SUFFIXES, with_tests=False)
    return named | {path.name for path in code if SCRIPTS_FOLDER in path.relative_to(module).parts[:-1]}


# CORE - AUDITS ---------------------------------------------------------------- #


def find_foreign_scripts(context: AuditContext) -> List[Finding]:
    """Report each line of the module's content and code that names a script of another known module, or a path into one."""
    folder = context.target.folder
    declared = {module: declared_object(module).get(SCRIPTS_FIELD) for module in dict.fromkeys((folder, *context.known_modules))}
    scripts = foreign_scripts.scripts_of_modules({module: names if isinstance(names, dict) else {} for module, names in declared.items()})
    files = [path for path in context.target.files(AUDITED_SUFFIXES, with_tests=False) if path.suffix in CODE_SUFFIXES or path.is_relative_to(folder / CONTENT_FOLDER)]
    own = scripts.pop(folder)
    return foreign_scripts.foreign_script_findings(files, folder, own, {module.name: names for module, names in scripts.items() if module != context.baseline_folder})


def find_loads_by_path(context: AuditContext) -> List[Finding]:
    """Report each use of the import state of Python and each bare import of a file of the module. The baseline loads the code of the modules, so there only the bare imports count."""
    return loads_by_path.loads_by_path_findings(context.target.files(PYTHON_SUFFIXES), context.target.folder, with_import_state=not context.is_baseline)


def find_option_owners(context: AuditContext) -> List[Finding]:
    """Report each line of a feature's code that reads an option which `module.json` holds under another feature."""
    declared = declared_object(context.target.folder)
    options, features = (declared.get(field) if isinstance(declared.get(field), dict) else {} for field in (OPTIONS_FIELD, FEATURES_KEY))
    library = list_text_files(context.engine_root / LIB_FOLDER_NAME, PYTHON_SUFFIXES, with_tests=False)
    return option_owners.option_owner_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, options, list(features), library)


def find_options_table(context: AuditContext) -> List[Finding]:
    """Report a README whose generated table of options differs from `module.json`. A README without the table's marker lines is not judged."""
    lines = read_lines(context.target.folder / README_FILE)
    if START_LINE not in lines:
        return []
    readme = "\n".join(lines)
    try:
        current = replace_options_table(readme, table_options(declared_object(context.target.folder)))
    except ValueError as error:
        return [Finding(OPTIONS_TABLE, README_FILE, 0, f"the table cannot be checked: {error}")]
    return [] if current == readme else [Finding(OPTIONS_TABLE, README_FILE, 0, f"the generated table of options differs from {MODULE_FILE_NAME}")]


def find_unused_options(context: AuditContext) -> List[Finding]:
    """Report each option of the module that no code of it names, itself or by a constant of `lib/` that holds its name, and no `when` marker of its content names."""
    declared = declared_object(context.target.folder)
    code = "\n".join(line for path in context.target.files(CODE_SUFFIXES, with_tests=False) for line in read_lines(path))
    marked = _marked_options(context)
    constants = _library_constants(context.engine_root)
    return [
        Finding(UNUSED_OPTIONS, MODULE_FILE_NAME, 0, f"no code of the module names the option {dotted}")
        for dotted, name in option_names(declared)
        if not any(mark == dotted or mark.startswith(f"{dotted}.") for mark in marked)
        and not any(re.search(rf"\b{re.escape(word)}\b", code) for word in (name, *constants.get(name, ())))
    ]


def find_scripts_by_path(context: AuditContext) -> List[Finding]:
    """Report each line of the texts of the module's content, and of its documents, that starts a script of a known module by its path or its file name."""
    folder = context.target.folder
    texts = [path for path in context.target.files(TEXTS_WITH_COMMANDS, with_tests=False) if path.is_relative_to(folder / CONTENT_FOLDER)]
    modules = list(dict.fromkeys((folder, *context.known_modules)))
    scripts = {path.name for module in modules for path in list_text_files(module, CODE_SUFFIXES, with_tests=False)}
    startable = set().union(*(_startable_scripts(module) for module in modules))
    return scripts_by_path.scripts_by_path_findings(texts, folder, scripts, _documents(context), startable)


def find_system_checks(context: AuditContext) -> List[Finding]:
    """Report each place where a module asks for the operating system. The baseline describes the machine to the modules, so none counts there."""
    return [] if context.is_baseline else system_checks.system_check_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder)


# The audits by name, in the order they run.
MODULE_AUDITS: Dict[str, Audit] = {
    foreign_scripts.AUDIT_NAME: find_foreign_scripts,
    LAYOUT: find_layout,
    loads_by_path.AUDIT_NAME: find_loads_by_path,
    missing_tests.AUDIT_NAME: lambda context: missing_tests.missing_test_findings(context.target.folder),
    MODULE_IMPORTS: find_module_imports,
    NAME_CLASHES: find_name_clashes,
    option_owners.AUDIT_NAME: find_option_owners,
    OPTIONS_TABLE: find_options_table,
    REFERENCES: find_references,
    scripts_by_path.AUDIT_NAME: find_scripts_by_path,
    system_checks.AUDIT_NAME: find_system_checks,
    unnamed_forms.AUDIT_NAME: lambda context: unnamed_forms.unnamed_form_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, context.engine_root),
    UNUSED_OPTIONS: find_unused_options,
    VALIDITY: find_validity,
}
