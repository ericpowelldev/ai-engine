"""The scripted audits that judge a module and the engine alike: each runs the same code on the files of its target."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import socket
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.creating.module import TEMPLATE_PARTS
from baseline.features.entry.python_version import MINIMUM_PYTHON_VERSION
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULE_FILE_NAME, PROFILE_CONFIGURATION_KEY, PROFILE_LIMITS_KEY

from .audit_context import AuditContext
from .declared import CONTENT_FOLDER, OPTIONS_FIELD, SCRIPTS_FIELD, content_types_of, declared_object, script_files, stock_profile_of, table_options
from .rules import brand_words, code_form, content_cuts, dead_code, documented_defaults, engine_words, file_name_literals, fixed_engine_root, import_layers, machine_paths, markdown_fences, module_names, named_parts, named_paths, names_of_tests, newer_python, older_forms, outside_places, passing_functions, personal_data, places_of_tests, python_commands, readme_levels, real_places, repeated_functions, repeated_lines, restated_defaults, session_exits, swallowed_errors, typed_caps, weak_tests, work_markers, writing
from .rules.findings import Finding
from .rules.files import AUDITED_SUFFIXES, CODE_SUFFIXES, DOCUMENT_SUFFIXES, list_text_files
from .rules.named_paths import EXAMPLES_FOLDER
from .rules.names_file import NAMES_FILE_LABEL
from .rules.neutral_parts import brands_of, neutral_engine_files, neutral_module_files
from .rules.python_code import PYTHON_SUFFIXES
from .target import is_in_engine
from .tests import TESTS, find_tests

# TYPES ---------------------------------------------------------------- #

Audit = Callable[[AuditContext], List[Finding]]

# CONSTANTS ---------------------------------------------------------------- #

JSON_SUFFIX = ".json"

# Shown before the path of a file of the engine that repeats something of a module.
ENGINE_PREFIX = "engine:"

# HELPERS ---------------------------------------------------------------- #


def _on_files(find: Callable[[Sequence[Path], Path], List[Finding]], **chosen: object) -> Audit:
    """Give the audit that judges each file of the target alone, on the files chosen."""
    return lambda context: find(context.target.files(**chosen), context.target.folder)


def _capping_limits(limits: dict) -> dict:
    """Give limits without each one of 0, which means no limit, so there is no value that a text could restate."""
    return {name: _capping_limits(value) if isinstance(value, dict) else value for name, value in limits.items() if isinstance(value, bool) or value != 0}


def _stock_profile_defaults(engine_root: Path, with_options: bool) -> List[dict]:
    """Give the defaults that the engine's own profile states: its limits, and with `with_options` the options of each module. None when it cannot be read."""
    try:
        profile = stock_profile_of(engine_root)
    except (OSError, ValueError):
        return []
    configuration = profile.get(PROFILE_CONFIGURATION_KEY) if with_options else None
    stated = [entry.get(OPTIONS_FIELD) for entry in configuration.values() if isinstance(entry, dict)] if isinstance(configuration, dict) else []
    limits = profile.get(PROFILE_LIMITS_KEY)
    return [*([_capping_limits(limits)] if isinstance(limits, dict) else []), *(declared for declared in stated if isinstance(declared, dict))]


def _engine_files(context: AuditContext, folders: Sequence[str], suffixes: Tuple[str, ...]) -> List[Path]:
    """List the engine's files, tests left out, that a module's own are compared with: those of the folders named that are not the module's. An engine is compared with itself alone."""
    if context.target.is_engine:
        return []
    files = [path for name in folders for path in list_text_files(context.engine_root / name, suffixes, with_tests=False)]
    return [path for path in files if not path.resolve().is_relative_to(context.target.folder)]


# CORE - AUDITS ---------------------------------------------------------------- #


def find_brand_words(context: AuditContext) -> List[Finding]:
    """Run `brand_words` on the neutral parts of the target."""
    folder, modules, is_engine = context.target.folder, context.known_modules, context.target.is_engine
    files = (neutral_engine_files if is_engine else neutral_module_files)(folder, brands_of(modules))
    return brand_words.brand_word_findings(files, folder, modules, with_file_names=is_engine)


def find_dead_code(context: AuditContext) -> List[Finding]:
    """Report each function of the target that no line of the engine's code, its modules included, or of the target names."""
    return dead_code.dead_code_findings(context.target.files(CODE_SUFFIXES), list_text_files(context.engine_root, CODE_SUFFIXES), context.target.folder)


def find_file_name_literals(context: AuditContext) -> List[Finding]:
    """Report each file or folder name of the engine that the target's code types."""
    names_file = context.engine_root / NAMES_FILE_LABEL
    return file_name_literals.file_name_literal_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, names_file)


def find_engine_words(context: AuditContext) -> List[Finding]:
    """Run `engine_words`, on a module outside the engine without its `content/`, whose words are the architect's own."""
    files = context.target.files((*DOCUMENT_SUFFIXES, *CODE_SUFFIXES))
    if not is_in_engine(context.target.folder, context.engine_root):
        files = [path for path in files if not path.is_relative_to(context.target.folder / CONTENT_FOLDER)]
    return engine_words.engine_word_findings(files, context.target.folder)


def find_fixed_engine_root(context: AuditContext) -> List[Finding]:
    """Report each script of the target that works on the engine's files and takes no argument for its folder."""
    return fixed_engine_root.fixed_engine_root_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, context.engine_root)


def find_import_layers(context: AuditContext) -> List[Finding]:
    """Report each import of the target's code, tests included, that breaks the order of the engine's parts."""
    return import_layers.import_layer_findings(context.target.files(PYTHON_SUFFIXES), context.target.folder, context.engine_root, MINIMUM_PYTHON_VERSION)


def find_machine_paths(context: AuditContext) -> List[Finding]:
    """Report each line of the target's text files, fixtures included, that names a home folder or this machine."""
    return machine_paths.machine_path_findings(context.target.files(with_fixtures=True, with_set_apart=True), context.target.folder, machine_paths.host_values(socket.gethostname()))


def find_module_names(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code that types the label of a known module, and in the baseline and the library, each that names a content-type of a module."""
    modules = [context.baseline_folder, *context.known_modules]
    labels = {label for label in (declared_object(module).get("name") for module in modules) if isinstance(label, str)}
    content_types = {name for module in modules for name in content_types_of(module)} - {AMENDMENTS_TYPE}
    return module_names.module_name_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, context.engine_root, labels, content_types)


def find_named_parts(context: AuditContext) -> List[Finding]:
    """Report each part that a document of the target names and its file lacks, and each document of a `docs/` folder that no other document of the target or of the engine points to."""
    folder = context.target.folder
    readers = list_text_files(context.engine_root, DOCUMENT_SUFFIXES)
    return named_parts.named_part_findings(context.target.files(DOCUMENT_SUFFIXES), folder, list(dict.fromkeys((folder, context.engine_root))), readers)


def find_named_paths(context: AuditContext) -> List[Finding]:
    """Report each path that a document of the target names and that does not exist."""
    folder = context.target.folder
    return named_paths.named_path_findings(context.target.files(DOCUMENT_SUFFIXES), folder, list(dict.fromkeys((folder, context.engine_root))))


def find_newer_python(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code, tests included, that the oldest Python which runs the engine cannot read or run."""
    return newer_python.newer_python_findings(context.target.files(PYTHON_SUFFIXES), context.target.folder, MINIMUM_PYTHON_VERSION)


def find_older_forms(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code that takes a second name for a key, an option, or a command, and each script that a `module.json` of the target declares twice."""
    declaring = [path for path in context.target.files((JSON_SUFFIX,), with_tests=False) if path.name == MODULE_FILE_NAME]
    declared = {path: declared_object(path.parent).get(SCRIPTS_FIELD) for path in declaring}
    scripts = {path: names for path, names in declared.items() if isinstance(names, dict)}
    return older_forms.older_form_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), context.target.folder, scripts)


def find_passing_functions(context: AuditContext) -> List[Finding]:
    """Report each function of the target's code, tests included, that only passes its call on, and that no line of the engine's code takes as a value."""
    return passing_functions.passing_function_findings(context.target.files(PYTHON_SUFFIXES), list_text_files(context.engine_root, PYTHON_SUFFIXES), context.target.folder)


def find_places_of_tests(context: AuditContext) -> List[Finding]:
    """Report each tests or fixtures folder of the target that is out of its place or mirrors nothing, and for the engine, each that its root, its baseline, or its library lacks."""
    code_parts = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME) if context.target.is_engine else ()
    return places_of_tests.places_of_tests_findings(context.target.folder, MODULE_FILE_NAME, code_parts, context.target.left_out)


def find_readme_levels(context: AuditContext) -> List[Finding]:
    """Report each line of the engine's `README.md` files that names what sits too deep. One outside of the engine, or inside an example, is not judged."""
    if not is_in_engine(context.target.folder, context.engine_root):
        return []
    examples = context.engine_root.resolve() / EXAMPLES_FOLDER
    documents = [path for path in context.target.files(DOCUMENT_SUFFIXES) if examples not in path.resolve().parent.parents]
    return readme_levels.readme_level_findings(documents, context.target.folder)


def find_real_places(context: AuditContext) -> List[Finding]:
    """Report each line of the target's tests that touches something real, where the program of an agent has the name of a brand."""
    return real_places.real_place_findings(context.target.files(PYTHON_SUFFIXES), context.target.folder, context.engine_root, brands_of(context.known_modules))


def find_repeated_functions(context: AuditContext) -> List[Finding]:
    """Report each function of the target whose body another file repeats: one of the target, or for a module, of the baseline or the library."""
    files = context.target.files(PYTHON_SUFFIXES, with_tests=False)
    others = _engine_files(context, (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME), PYTHON_SUFFIXES)
    return repeated_functions.repeated_function_findings(files, context.target.folder, others, context.engine_root, ENGINE_PREFIX)


def find_repeated_lines(context: AuditContext) -> List[Finding]:
    """Report each long line, and in code each constant and each stretch of a shell script, that appears twice: among the engine's documents and code, or among a module's audited files, or also in a document of the engine or of its modules."""
    suffixes = (*DOCUMENT_SUFFIXES, *CODE_SUFFIXES) if context.target.is_engine else AUDITED_SUFFIXES
    # A repeated line is found at its first place, so the files inside the limits come first.
    files = sorted(context.target.files(suffixes, with_tests=False), key=lambda path: not context.is_within_limits(path))
    templates = list_text_files(context.engine_root.joinpath(*TEMPLATE_PARTS), DOCUMENT_SUFFIXES)
    return repeated_lines.repeated_line_findings(files, context.target.folder, _engine_files(context, ("",), DOCUMENT_SUFFIXES), context.engine_root, ENGINE_PREFIX, templates)


def find_restated_defaults(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code that states a value for an option that the `module.json` behind that code declares, and each sentence, table row, and comment that states the default of an option or a limit of the engine's own profile: an option of the module or of the baseline, and for the engine, of any of its modules."""
    folder, code = context.target.folder, context.target.files(PYTHON_SUFFIXES, with_tests=False)
    library = list_text_files(context.engine_root / LIB_FOLDER_NAME, PYTHON_SUFFIXES, with_tests=False)
    in_code = restated_defaults.restated_default_findings(code, folder, table_options(declared_object(context.declaring_folder)), library)
    declaring = list(dict.fromkeys((context.declaring_folder, context.baseline_folder, *(context.stock_modules if context.target.is_engine else ()))))
    declarations = [table_options(declared_object(module)) for module in declaring]
    declarations.extend(_stock_profile_defaults(context.engine_root, context.target.is_engine))
    items = [path for path in context.target.files((JSON_SUFFIX,), with_tests=False) if path.is_relative_to(folder / CONTENT_FOLDER)]
    return in_code + documented_defaults.documented_default_findings([*context.target.files(DOCUMENT_SUFFIXES), *items, *code], folder, declarations)


def find_session_exits(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code that ends the process where no script of its own runs."""
    files = context.target.files(PYTHON_SUFFIXES, with_tests=False)
    return session_exits.session_exit_findings(files, context.target.folder, context.engine_root, script_files(context.declaring_folder))


def find_typed_caps(context: AuditContext) -> List[Finding]:
    """Report each line of the target's code that types the number of a cap on content, in place of a limit of a profile."""
    library = list_text_files(context.engine_root / LIB_FOLDER_NAME, PYTHON_SUFFIXES, with_tests=False)
    return typed_caps.typed_cap_findings(context.target.files(PYTHON_SUFFIXES, with_tests=False), library, context.target.folder)


def find_weak_tests(context: AuditContext) -> List[Finding]:
    """Report each test of the target that asserts nothing, or nothing that can fail."""
    return weak_tests.weak_test_findings(context.target.files(PYTHON_SUFFIXES), context.target.folder, context.engine_root)


# The audits by name, in the order they run.
SHARED_AUDITS: Dict[str, Audit] = {
    brand_words.AUDIT_NAME: find_brand_words,
    code_form.AUDIT_NAME: _on_files(code_form.code_form_findings, suffixes=CODE_SUFFIXES),
    content_cuts.AUDIT_NAME: _on_files(content_cuts.content_cut_findings, suffixes=CODE_SUFFIXES, with_tests=False),
    dead_code.AUDIT_NAME: find_dead_code,
    engine_words.AUDIT_NAME: find_engine_words,
    file_name_literals.AUDIT_NAME: find_file_name_literals,
    fixed_engine_root.AUDIT_NAME: find_fixed_engine_root,
    import_layers.AUDIT_NAME: find_import_layers,
    machine_paths.AUDIT_NAME: find_machine_paths,
    markdown_fences.AUDIT_NAME: _on_files(markdown_fences.markdown_fence_findings, suffixes=DOCUMENT_SUFFIXES),
    module_names.AUDIT_NAME: find_module_names,
    named_parts.AUDIT_NAME: find_named_parts,
    named_paths.AUDIT_NAME: find_named_paths,
    names_of_tests.AUDIT_NAME: _on_files(names_of_tests.name_of_test_findings, suffixes=PYTHON_SUFFIXES),
    newer_python.AUDIT_NAME: find_newer_python,
    older_forms.AUDIT_NAME: find_older_forms,
    outside_places.AUDIT_NAME: _on_files(outside_places.outside_place_findings, suffixes=CODE_SUFFIXES, with_tests=False),
    passing_functions.AUDIT_NAME: find_passing_functions,
    personal_data.AUDIT_NAME: _on_files(personal_data.personal_data_findings, with_fixtures=True, with_set_apart=True),
    places_of_tests.AUDIT_NAME: find_places_of_tests,
    python_commands.AUDIT_NAME: _on_files(python_commands.python_command_findings, suffixes=DOCUMENT_SUFFIXES),
    readme_levels.AUDIT_NAME: find_readme_levels,
    real_places.AUDIT_NAME: find_real_places,
    repeated_functions.AUDIT_NAME: find_repeated_functions,
    repeated_lines.AUDIT_NAME: find_repeated_lines,
    restated_defaults.AUDIT_NAME: find_restated_defaults,
    session_exits.AUDIT_NAME: find_session_exits,
    swallowed_errors.AUDIT_NAME: _on_files(swallowed_errors.swallowed_error_findings, suffixes=PYTHON_SUFFIXES),
    TESTS: find_tests,
    typed_caps.AUDIT_NAME: find_typed_caps,
    weak_tests.AUDIT_NAME: find_weak_tests,
    work_markers.AUDIT_NAME: _on_files(work_markers.work_marker_findings, suffixes=AUDITED_SUFFIXES),
    writing.AUDIT_NAME: _on_files(writing.writing_findings, with_fixtures=True),
}
